from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.kardex_inventario import KardexInventario
from app.models.enums import TipoMovimientoKardex


async def registrar_movimiento(
    db: AsyncSession,
    id_producto: int,
    id_usuario: int,
    tipo_movimiento: TipoMovimientoKardex,
    cantidad: int,
    id_lote: int | None = None,
    id_detalle: int | None = None,
    justificacion: str | None = None,
) -> KardexInventario:
    mov = KardexInventario(
        id_producto=id_producto,
        id_lote=id_lote,
        id_detalle=id_detalle,
        id_usuario=id_usuario,
        tipo_movimiento=tipo_movimiento,
        cantidad=cantidad,
        justificacion=justificacion,
    )
    db.add(mov)
    return mov


async def listar_movimientos(
    db: AsyncSession,
    id_producto: int | None = None,
    tipo: str | None = None,
    fecha_desde: datetime | None = None,
    fecha_hasta: datetime | None = None,
) -> list[KardexInventario]:
    query = select(KardexInventario).options(
        selectinload(KardexInventario.producto),
        selectinload(KardexInventario.lote),
        selectinload(KardexInventario.usuario),
    )

    if id_producto is not None:
        query = query.where(KardexInventario.id_producto == id_producto)
    if tipo:
        query = query.where(KardexInventario.tipo_movimiento == tipo)
    if fecha_desde:
        query = query.where(KardexInventario.fecha_movimiento >= fecha_desde)
    if fecha_hasta:
        query = query.where(KardexInventario.fecha_movimiento <= fecha_hasta)

    query = query.order_by(KardexInventario.fecha_movimiento.desc())
    result = await db.execute(query)
    return list(result.scalars().all())


async def listar_movimientos_producto(
    db: AsyncSession, id_producto: int
) -> list[KardexInventario]:
    return await listar_movimientos(db, id_producto=id_producto)
