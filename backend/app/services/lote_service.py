from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.lotes import Lote
from app.models.productos import Producto
from app.models.logs_sistema import LogSistema
from app.models.enums import EstadoLote, TipoMovimientoKardex
from app.core.exceptions import NotFoundError, BusinessError
from app.schemas.lotes import LoteCreate, LoteUpdate
from app.services import kardex_service


async def listar_lotes(
    db: AsyncSession,
    id_producto: int | None = None,
    estado: str | None = None,
    proximos_vencer: bool = False,
) -> list[Lote]:
    query = (
        select(Lote)
        .options(selectinload(Lote.producto))
        .where(Lote.is_deleted == False)
    )

    if id_producto is not None:
        query = query.where(Lote.id_producto == id_producto)

    if proximos_vencer:
        fecha_limite = datetime.utcnow() + timedelta(days=7)
        query = query.where(
            Lote.estado == EstadoLote.ACTIVO,
            Lote.fecha_vencimiento <= fecha_limite,
        )
    elif estado:
        query = query.where(Lote.estado == estado)

    result = await db.execute(query)
    return list(result.scalars().all())


async def obtener_lote(db: AsyncSession, id: int) -> Lote:
    result = await db.execute(
        select(Lote).options(selectinload(Lote.producto)).where(Lote.id_lote == id)
    )
    lote = result.scalar_one_or_none()
    if not lote:
        raise NotFoundError("Lote", id)
    return lote


async def crear_lote(db: AsyncSession, data: LoteCreate, id_usuario: int) -> Lote:
    producto = await db.execute(
        select(Producto)
        .where(Producto.id_producto == data.id_producto)
        .with_for_update()
    )
    prod = producto.scalar_one_or_none()
    if not prod:
        raise BusinessError("Producto no existe")

    lote_kwargs = {
        "id_producto": data.id_producto,
        "fecha_vencimiento": data.fecha_vencimiento,
        "cantidad_inicial": data.cantidad_inicial,
        "stock_actual": data.cantidad_inicial,
        "estado": EstadoLote.ACTIVO,
    }
    if data.fecha_ingreso:
        lote_kwargs["fecha_ingreso"] = data.fecha_ingreso

    lote = Lote(**lote_kwargs)
    db.add(lote)
    prod.stock_actual += data.cantidad_inicial
    await db.flush()

    await kardex_service.registrar_movimiento(
        db,
        id_producto=data.id_producto,
        id_lote=lote.id_lote,
        id_usuario=id_usuario,
        tipo_movimiento=TipoMovimientoKardex.INGRESO,
        cantidad=data.cantidad_inicial,
        justificacion=f"Ingreso de lote #{lote.id_lote}",
    )

    log = LogSistema(
        id_usuario=id_usuario,
        modulo="lotes",
        accion="INGRESO_LOTE",
        detalle=f"Lote #{lote.id_lote} — Producto #{data.id_producto} — Cantidad: {data.cantidad_inicial}",
    )
    db.add(log)

    await db.commit()
    await db.refresh(lote)
    return await obtener_lote(db, lote.id_lote)


async def actualizar_lote(db: AsyncSession, id: int, data: LoteUpdate) -> Lote:
    lote = await obtener_lote(db, id)

    update_data = data.model_dump(exclude_unset=True)

    if "estado" in update_data:
        try:
            update_data["estado"] = EstadoLote(update_data["estado"])
        except ValueError:
            raise BusinessError(
                f"Estado invalido. Valores: {[e.value for e in EstadoLote]}"
            )

    for field, value in update_data.items():
        setattr(lote, field, value)

    await db.commit()
    await db.refresh(lote)
    return await obtener_lote(db, lote.id_lote)


async def soft_delete_lote(db: AsyncSession, id: int, id_usuario: int) -> Lote:
    lote_result = await db.execute(
        select(Lote)
        .options(selectinload(Lote.producto))
        .where(Lote.id_lote == id)
        .with_for_update()
    )
    lote = lote_result.scalar_one_or_none()
    if not lote:
        raise NotFoundError("Lote", id)

    producto = await db.execute(
        select(Producto)
        .where(Producto.id_producto == lote.id_producto)
        .with_for_update()
    )
    prod = producto.scalar_one_or_none()

    stock_a_restar = lote.stock_actual
    lote.stock_actual = 0
    lote.is_deleted = True

    if prod and stock_a_restar > 0:
        prod.stock_actual -= stock_a_restar
        await db.flush()

    await kardex_service.registrar_movimiento(
        db,
        id_producto=lote.id_producto,
        id_lote=lote.id_lote,
        id_usuario=id_usuario,
        tipo_movimiento=TipoMovimientoKardex.MERMA,
        cantidad=-stock_a_restar,
        justificacion=f"Eliminacion de lote #{lote.id_lote}",
    )

    log = LogSistema(
        id_usuario=id_usuario,
        modulo="lotes",
        accion="ELIMINAR_LOTE",
        detalle=f"Lote #{lote.id_lote} eliminado — Producto #{lote.id_producto} — Stock ajustado: -{stock_a_restar}",
    )
    db.add(log)

    await db.commit()
    await db.refresh(lote)
    return lote


async def listar_lotes_proximos_vencer(db: AsyncSession, dias: int = 7) -> list[Lote]:
    fecha_limite = datetime.utcnow() + timedelta(days=dias)
    result = await db.execute(
        select(Lote)
        .options(selectinload(Lote.producto))
        .where(
            Lote.estado == EstadoLote.ACTIVO,
            Lote.fecha_vencimiento <= fecha_limite,
            Lote.is_deleted == False,
        )
        .order_by(Lote.fecha_vencimiento)
    )
    return list(result.scalars().all())


async def descartar_lotes_vencidos(db: AsyncSession) -> int:
    """Verifica los lotes vencidos con stock > 0, los pone a 0 y registra la merma en el Kardex."""
    ahora = datetime.utcnow()
    query = (
        select(Lote)
        .options(selectinload(Lote.producto))
        .where(
            Lote.fecha_vencimiento < ahora,
            Lote.stock_actual > 0,
            Lote.estado == EstadoLote.ACTIVO,
            Lote.is_deleted == False,
        )
        .with_for_update()
    )
    result = await db.execute(query)
    lotes_vencidos = list(result.scalars().all())

    # Obtener el primer usuario de la base de datos para no violar restricciones de clave foranea (logs/kardex)
    from app.models.usuarios import Usuario
    user_query = await db.execute(select(Usuario))
    primer_usuario = user_query.scalars().first()
    id_usuario_sistema = primer_usuario.id_usuario if primer_usuario else 1

    count = 0
    for lote in lotes_vencidos:
        prod = lote.producto
        stock_a_restar = lote.stock_actual

        # 1. Ajustar stock del lote y su estado
        lote.stock_actual = 0
        lote.estado = EstadoLote.VENCIDO

        # 2. Ajustar stock del producto global
        if prod:
            prod.stock_actual = max(0, prod.stock_actual - stock_a_restar)
            await db.flush()

        # 3. Registrar movimiento de merma en el Kardex
        await kardex_service.registrar_movimiento(
            db,
            id_producto=lote.id_producto,
            id_lote=lote.id_lote,
            id_usuario=id_usuario_sistema,
            tipo_movimiento=TipoMovimientoKardex.MERMA,
            cantidad=-stock_a_restar,
            justificacion=f"Descarte automático de lote vencido #{lote.id_lote}",
        )

        # 4. Registrar log del sistema
        log = LogSistema(
            id_usuario=id_usuario_sistema,
            modulo="lotes",
            accion="DESCARTE_AUTOMATICO_VENCIDO",
            detalle=f"Lote #{lote.id_lote} vencido descartado automáticamente. Producto #{lote.id_producto} — Stock ajustado: -{stock_a_restar}",
        )
        db.add(log)
        count += 1

    if count > 0:
        await db.commit()

    return count
