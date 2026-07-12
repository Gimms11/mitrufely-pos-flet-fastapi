from datetime import date
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.models.ventas import Venta
from app.models.detalles_venta import DetalleVenta
from app.models.productos import Producto
from app.models.categorias import Categoria
from app.models.turnos_caja import TurnoCaja
from app.models.movimientos_caja import MovimientoCaja
from app.models.movimientos_puntos import MovimientoPuntos
from app.models.clientes import Cliente
from app.models.enums import EstadoVenta, TipoMovimientoCaja, TipoMovimientoPuntos
from app.services import producto_service


async def reporte_ventas(
    db: AsyncSession,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    id_categoria: int | None = None,
    agrupar_por: str = "producto",
) -> list[dict]:
    if agrupar_por == "producto":
        query = (
            select(
                Producto.nombre.label("producto"),
                Categoria.nombre.label("categoria"),
                func.sum(DetalleVenta.cantidad).label("cantidad_vendida"),
                func.sum(DetalleVenta.subtotal).label("total_ventas"),
                func.count(func.distinct(DetalleVenta.id_venta)).label("ventas_count"),
            )
            .join(Producto, DetalleVenta.id_producto == Producto.id_producto)
            .join(Categoria, Producto.id_categoria == Categoria.id_categoria)
            .join(Venta, DetalleVenta.id_venta == Venta.id_venta)
            .where(Venta.estado != EstadoVenta.ANULADO)
            .group_by(DetalleVenta.id_producto, Producto.nombre, Categoria.nombre)
        )
    elif agrupar_por == "categoria":
        query = (
            select(
                Categoria.nombre.label("producto"),
                Categoria.nombre.label("categoria"),
                func.sum(DetalleVenta.cantidad).label("cantidad_vendida"),
                func.sum(DetalleVenta.subtotal).label("total_ventas"),
                func.count(func.distinct(DetalleVenta.id_venta)).label("ventas_count"),
            )
            .join(Producto, DetalleVenta.id_producto == Producto.id_producto)
            .join(Categoria, Producto.id_categoria == Categoria.id_categoria)
            .join(Venta, DetalleVenta.id_venta == Venta.id_venta)
            .where(Venta.estado != EstadoVenta.ANULADO)
            .group_by(Categoria.nombre)
        )
    elif agrupar_por == "dia":
        query = (
            select(
                func.date(Venta.fecha_venta).label("producto"),
                func.date(Venta.fecha_venta).label("categoria"),
                func.sum(DetalleVenta.cantidad).label("cantidad_vendida"),
                func.sum(DetalleVenta.subtotal).label("total_ventas"),
                func.count(func.distinct(DetalleVenta.id_venta)).label("ventas_count"),
            )
            .join(DetalleVenta, DetalleVenta.id_venta == Venta.id_venta)
            .where(Venta.estado != EstadoVenta.ANULADO)
            .group_by(func.date(Venta.fecha_venta))
        )
    elif agrupar_por == "cajero":
        query = (
            select(
                Venta.id_usuario_cajero.label("producto"),
                Venta.id_usuario_cajero.label("categoria"),
                func.sum(DetalleVenta.cantidad).label("cantidad_vendida"),
                func.sum(DetalleVenta.subtotal).label("total_ventas"),
                func.count(func.distinct(DetalleVenta.id_venta)).label("ventas_count"),
            )
            .join(DetalleVenta, DetalleVenta.id_venta == Venta.id_venta)
            .where(Venta.estado != EstadoVenta.ANULADO)
            .group_by(Venta.id_usuario_cajero)
        )
    else:
        query = (
            select(
                Producto.nombre.label("producto"),
                Categoria.nombre.label("categoria"),
                func.sum(DetalleVenta.cantidad).label("cantidad_vendida"),
                func.sum(DetalleVenta.subtotal).label("total_ventas"),
                func.count(func.distinct(DetalleVenta.id_venta)).label("ventas_count"),
            )
            .join(Producto, DetalleVenta.id_producto == Producto.id_producto)
            .join(Categoria, Producto.id_categoria == Categoria.id_categoria)
            .join(Venta, DetalleVenta.id_venta == Venta.id_venta)
            .where(Venta.estado != EstadoVenta.ANULADO)
            .group_by(DetalleVenta.id_producto, Producto.nombre, Categoria.nombre)
        )

    if fecha_desde:
        if agrupar_por in ("producto", "categoria"):
            query = query.where(func.date(Venta.fecha_venta) >= fecha_desde)
        else:
            query = query.where(func.date(Venta.fecha_venta) >= fecha_desde)
    if fecha_hasta:
        query = query.where(func.date(Venta.fecha_venta) <= fecha_hasta)
    if id_categoria and agrupar_por in ("producto", "categoria"):
        query = query.where(Producto.id_categoria == id_categoria)

    query = query.order_by(func.sum(DetalleVenta.subtotal).desc())
    result = await db.execute(query)
    rows = result.all()

    return [
        {
            "producto": str(row.producto) if row.producto is not None else None,
            "categoria": str(row.categoria) if row.categoria is not None else None,
            "cantidad_vendida": row.cantidad_vendida,
            "total_ventas": row.total_ventas,
            "ventas_count": row.ventas_count,
        }
        for row in rows
    ]


async def reporte_stock_bajo(db: AsyncSession) -> list[dict]:
    productos = await producto_service.listar_stock_bajo(db)
    return [
        {
            "id_producto": p.id_producto,
            "nombre": p.nombre,
            "categoria": p.categoria.nombre if p.categoria else None,
            "stock_actual": p.stock_actual,
            "stock_minimo": p.stock_minimo,
            "deficit": p.stock_actual - p.stock_minimo,
            "precio": p.precio,
        }
        for p in productos
    ]


async def reporte_cuadre_caja(
    db: AsyncSession,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
    id_usuario: int | None = None,
) -> list[dict]:
    query = select(TurnoCaja).options(
        selectinload(TurnoCaja.caja),
        selectinload(TurnoCaja.usuario),
    )

    if fecha_desde:
        query = query.where(func.date(TurnoCaja.fecha_apertura) >= fecha_desde)
    if fecha_hasta:
        query = query.where(func.date(TurnoCaja.fecha_apertura) <= fecha_hasta)
    if id_usuario:
        query = query.where(TurnoCaja.id_usuario == id_usuario)

    query = query.order_by(TurnoCaja.fecha_apertura.desc())
    result = await db.execute(query)
    turnos = result.scalars().all()

    if not turnos:
        return []

    turno_ids = [t.id_turno for t in turnos]
    turno_map = {t.id_turno: t for t in turnos}

    ingresos_agg = await db.execute(
        select(
            MovimientoCaja.id_turno,
            func.coalesce(func.sum(MovimientoCaja.monto), 0).label("total"),
        )
        .where(
            MovimientoCaja.id_turno.in_(turno_ids),
            MovimientoCaja.tipo == TipoMovimientoCaja.INGRESO,
        )
        .group_by(MovimientoCaja.id_turno)
    )
    ingresos_map = {row.id_turno: Decimal(str(row.total)) for row in ingresos_agg.all()}

    egresos_agg = await db.execute(
        select(
            MovimientoCaja.id_turno,
            func.coalesce(func.sum(MovimientoCaja.monto), 0).label("total"),
        )
        .where(
            MovimientoCaja.id_turno.in_(turno_ids),
            MovimientoCaja.tipo == TipoMovimientoCaja.EGRESO,
        )
        .group_by(MovimientoCaja.id_turno)
    )
    egresos_map = {row.id_turno: Decimal(str(row.total)) for row in egresos_agg.all()}

    ventas_agg = await db.execute(
        select(
            Venta.id_turno,
            func.count(Venta.id_venta).label("cantidad"),
        )
        .where(Venta.id_turno.in_(turno_ids))
        .group_by(Venta.id_turno)
    )
    ventas_map = {row.id_turno: row.cantidad for row in ventas_agg.all()}

    reporte = []
    for turno in turnos:
        total_ingresos = ingresos_map.get(turno.id_turno, Decimal("0"))
        total_egresos = egresos_map.get(turno.id_turno, Decimal("0"))
        saldo_inicial = turno.saldo_inicial or Decimal("0")
        saldo_esperado = saldo_inicial + total_ingresos - total_egresos
        diferencia = (
            turno.saldo_final_real - saldo_esperado
            if turno.saldo_final_real is not None
            else None
        )
        cantidad_ventas = ventas_map.get(turno.id_turno, 0)

        reporte.append(
            {
                "id_turno": turno.id_turno,
                "caja": turno.caja.nombre if turno.caja else None,
                "usuario": f"{turno.usuario.nombres} {turno.usuario.apellidos}"
                if turno.usuario
                else None,
                "fecha_apertura": turno.fecha_apertura,
                "fecha_cierre": turno.fecha_cierre,
                "saldo_inicial": saldo_inicial,
                "total_ingresos": total_ingresos,
                "total_egresos": total_egresos,
                "saldo_esperado": saldo_esperado,
                "saldo_final_real": turno.saldo_final_real,
                "diferencia": diferencia,
                "cantidad_ventas": cantidad_ventas,
            }
        )

    return reporte


async def reporte_puntos(
    db: AsyncSession,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
) -> dict:
    acumulados_query = select(
        func.coalesce(func.sum(MovimientoPuntos.cantidad), 0)
    ).where(MovimientoPuntos.tipo_movimiento == TipoMovimientoPuntos.ACUMULACION)

    canjeados_query = select(
        func.coalesce(func.sum(func.abs(MovimientoPuntos.cantidad)), 0)
    ).where(MovimientoPuntos.tipo_movimiento == TipoMovimientoPuntos.CANJE)

    expirados_query = select(
        func.coalesce(func.sum(func.abs(MovimientoPuntos.cantidad)), 0)
    ).where(MovimientoPuntos.tipo_movimiento == TipoMovimientoPuntos.EXPIRACION)

    if fecha_desde:
        acumulados_query = acumulados_query.where(
            func.date(MovimientoPuntos.fecha_movimiento) >= fecha_desde
        )
        canjeados_query = canjeados_query.where(
            func.date(MovimientoPuntos.fecha_movimiento) >= fecha_desde
        )
        expirados_query = expirados_query.where(
            func.date(MovimientoPuntos.fecha_movimiento) >= fecha_desde
        )
    if fecha_hasta:
        acumulados_query = acumulados_query.where(
            func.date(MovimientoPuntos.fecha_movimiento) <= fecha_hasta
        )
        canjeados_query = canjeados_query.where(
            func.date(MovimientoPuntos.fecha_movimiento) <= fecha_hasta
        )
        expirados_query = expirados_query.where(
            func.date(MovimientoPuntos.fecha_movimiento) <= fecha_hasta
        )

    acum_result = await db.execute(acumulados_query)
    puntos_acumulados = acum_result.scalar() or 0

    canj_result = await db.execute(canjeados_query)
    puntos_canjeados = canj_result.scalar() or 0

    exp_result = await db.execute(expirados_query)
    puntos_expirados = exp_result.scalar() or 0

    saldo_result = await db.execute(
        select(func.coalesce(func.sum(Cliente.puntos_actuales), 0)).where(
            Cliente.is_deleted == False
        )
    )
    saldo_actual_total = saldo_result.scalar() or 0

    clientes_result = await db.execute(
        select(func.count(Cliente.id_cliente)).where(
            Cliente.puntos_actuales > 0,
            Cliente.is_deleted == False,
        )
    )
    clientes_con_puntos = clientes_result.scalar() or 0

    top_result = await db.execute(
        select(Cliente)
        .where(Cliente.puntos_actuales > 0, Cliente.is_deleted == False)
        .order_by(Cliente.puntos_actuales.desc())
        .limit(5)
    )
    top_clientes = top_result.scalars().all()

    top_list = []
    for c in top_clientes:
        hist_result = await db.execute(
            select(func.coalesce(func.sum(MovimientoPuntos.cantidad), 0)).where(
                MovimientoPuntos.id_cliente == c.id_cliente,
                MovimientoPuntos.tipo_movimiento == TipoMovimientoPuntos.ACUMULACION,
            )
        )
        total_hist = hist_result.scalar() or 0
        nombre = f"{c.nombres} {c.apellido_paterno} {c.apellido_materno}".strip()
        top_list.append(
            {
                "id_cliente": c.id_cliente,
                "cliente": nombre,
                "puntos_actuales": c.puntos_actuales,
                "total_acumulado_historico": total_hist,
            }
        )

    return {
        "puntos_acumulados": puntos_acumulados,
        "puntos_canjeados": puntos_canjeados,
        "puntos_expirados": puntos_expirados,
        "saldo_actual_total": saldo_actual_total,
        "clientes_con_puntos": clientes_con_puntos,
        "top_clientes": top_list,
    }
