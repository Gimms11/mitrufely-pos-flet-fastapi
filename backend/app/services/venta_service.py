from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.models.ventas import Venta
from app.models.detalles_venta import DetalleVenta
from app.models.metodos_pago import MetodoPago
from app.models.documentos import Documento
from app.models.historial_estados_venta import HistorialEstadoVenta
from app.models.lotes import Lote
from app.models.productos import Producto
from app.models.clientes import Cliente
from app.models.turnos_caja import TurnoCaja
from app.models.movimientos_caja import MovimientoCaja
from app.models.movimientos_puntos import MovimientoPuntos
from app.models.configuracion_recompensas import ConfiguracionRecompensas
from app.models.logs_sistema import LogSistema
from app.models.kardex_inventario import KardexInventario
from app.models.enums import (
    EstadoLote,
    EstadoVenta,
    EstadoPago,
    EstadoTurno,
    TipoDetalle,
    TipoMovimientoKardex,
    TipoMovimientoCaja,
    TipoMovimientoPuntos,
    TipoDocumentoFiscal,
)
from app.core.exceptions import NotFoundError, BusinessError
from app.core.config import get_settings
from app.schemas.ventas import VentaCreate
from app.services import kardex_service


async def crear_venta(
    db: AsyncSession, data: VentaCreate, id_usuario: int, ip_origen: str | None = None
) -> Venta:
    settings = get_settings()
    turno = await _validar_turno_abierto(db, id_usuario)
    cliente = await _validar_cliente(db, data.id_cliente)

    config_recompensas = await _obtener_config_recompensas(db)

    puntos_canjeados = 0
    descuento_puntos = Decimal("0")
    if data.usar_puntos > 0:
        puntos_canjeados, descuento_puntos = await _calcular_canje_puntos(
            db, cliente, data.usar_puntos
        )
        cliente.puntos_actuales -= puntos_canjeados

    subtotal = sum(Decimal(str(d.cantidad)) * d.precio_unitario for d in data.detalles)
    total_igv = subtotal * Decimal(str(settings.IGV_RATE))
    total_antes_descuento = subtotal + total_igv
    total = total_antes_descuento - descuento_puntos

    suma_pagos = sum(p.monto for p in data.metodos_pago)
    # Tolerancia de 1 centimo (0.01) para absorber diferencias de redondeo
    # entre el total calculado por el frontend (flotante) y el del backend (Decimal).
    if suma_pagos < total - Decimal("0.01"):
        raise BusinessError(
            f"Suma de pagos (S/. {suma_pagos}) no cubre el total (S/. {total}). "
            f"Faltan S/. {total - suma_pagos}."
        )

    await _validar_stock_global(db, data.detalles)

    venta = Venta(
        id_cliente=data.id_cliente,
        id_usuario_cajero=id_usuario,
        id_turno=turno.id_turno,
        id_promocion=data.id_promocion,
        tipo_entrega=data.tipo_entrega,
        estado=EstadoVenta.PAGADO,
        estado_pago=EstadoPago.PAGADO,
        subtotal_productos=subtotal,
        costo_envio=Decimal("0"),
        total_igv=total_igv,
        total=total,
        direccion_envio=data.direccion_envio,
        referencia_envio=data.referencia_envio,
        puntos_utilizados=puntos_canjeados,
    )
    db.add(venta)
    await db.flush()

    detalles_ordenados = sorted(data.detalles, key=lambda d: d.id_producto)
    for detalle_data in detalles_ordenados:
        detalle = DetalleVenta(
            id_venta=venta.id_venta,
            id_producto=detalle_data.id_producto,
            cantidad=detalle_data.cantidad,
            precio_unitario=detalle_data.precio_unitario,
            subtotal=Decimal(str(detalle_data.cantidad)) * detalle_data.precio_unitario,
            tipo_detalle=TipoDetalle.PRODUCTO,
        )
        db.add(detalle)
        await db.flush()
        await _descontar_lotes_fefo(db, detalle, id_usuario)

    for pago_data in data.metodos_pago:
        pago = MetodoPago(
            id_venta=venta.id_venta,
            tipo_pago=pago_data.tipo_pago,
            monto=pago_data.monto,
            numero_operacion=pago_data.numero_operacion,
        )
        db.add(pago)

    documento = await _generar_documento(db, venta, cliente, data.tipo_documento)
    db.add(documento)

    if (
        data.tipo_documento == TipoDocumentoFiscal.BOLETA.value
        and cliente.numero_documento
        and config_recompensas
    ):
        puntos_ganados = await _acumular_puntos(
            db, venta, cliente, config_recompensas, id_usuario, total_antes_descuento
        )
        venta.puntos_ganados = puntos_ganados

    if data.usar_puntos > 0:
        await _registrar_canje_puntos(db, venta, cliente, puntos_canjeados, id_usuario)

    historial = HistorialEstadoVenta(
        id_venta=venta.id_venta,
        estado=EstadoVenta.PAGADO,
        id_usuario=id_usuario,
    )
    db.add(historial)

    movimiento_caja = MovimientoCaja(
        id_turno=turno.id_turno,
        tipo=TipoMovimientoCaja.INGRESO,
        monto=total,
        descripcion=f"Venta #{venta.id_venta}",
    )
    db.add(movimiento_caja)

    log = LogSistema(
        id_usuario=id_usuario,
        modulo="ventas",
        accion="CREAR_VENTA",
        detalle=f"Venta #{venta.id_venta} — Total: S/ {float(total):.2f} — Cliente: {cliente.numero_documento}",
        ip_origen=ip_origen,
    )
    db.add(log)

    await db.commit()
    return await obtener_venta_completa(db, venta.id_venta)


async def obtener_venta_completa(
    db: AsyncSession, id_venta: int, for_update: bool = False
) -> Venta:
    query = (
        select(Venta)
        .options(
            selectinload(Venta.cliente),
            selectinload(Venta.cajero),
            selectinload(Venta.detalles).selectinload(DetalleVenta.producto),
            selectinload(Venta.metodos_pago),
            selectinload(Venta.documento),
        )
        .where(Venta.id_venta == id_venta)
    )
    if for_update:
        query = query.with_for_update()
    result = await db.execute(query)
    venta = result.scalar_one_or_none()
    if not venta:
        raise NotFoundError("Venta", id_venta)
    return venta


async def listar_ventas(
    db: AsyncSession,
    pagina: int = 1,
    limite: int = 20,
    fecha_desde: datetime | None = None,
    fecha_hasta: datetime | None = None,
    estado: str | None = None,
    id_cajero: int | None = None,
) -> tuple[list[Venta], int]:
    query = select(Venta).options(
        selectinload(Venta.cliente),
        selectinload(Venta.cajero),
    )
    count_query = select(func.count(Venta.id_venta))

    if fecha_desde:
        query = query.where(Venta.fecha_venta >= fecha_desde)
        count_query = count_query.where(Venta.fecha_venta >= fecha_desde)
    if fecha_hasta:
        query = query.where(Venta.fecha_venta <= fecha_hasta)
        count_query = count_query.where(Venta.fecha_venta <= fecha_hasta)
    if estado:
        query = query.where(Venta.estado == estado)
        count_query = count_query.where(Venta.estado == estado)
    if id_cajero:
        query = query.where(Venta.id_usuario_cajero == id_cajero)
        count_query = count_query.where(Venta.id_usuario_cajero == id_cajero)

    result_total = await db.execute(count_query)
    total = result_total.scalar()

    query = (
        query.order_by(Venta.fecha_venta.desc())
        .offset((pagina - 1) * limite)
        .limit(limite)
    )
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def anular_venta(
    db: AsyncSession, id_venta: int, justificacion: str, id_usuario: int
) -> Venta:
    venta = await obtener_venta_completa(db, id_venta, for_update=True)

    if venta.estado != EstadoVenta.PAGADO:
        raise BusinessError("Solo se pueden anular ventas en estado PAGADO")

    venta.estado = EstadoVenta.ANULADO
    venta.estado_pago = EstadoPago.PENDIENTE

    ahora = datetime.utcnow()
    for detalle in venta.detalles:
        kardex_entries = await db.execute(
            select(KardexInventario).where(
                KardexInventario.id_detalle == detalle.id_detalle,
                KardexInventario.tipo_movimiento == TipoMovimientoKardex.VENTA,
            )
        )
        entries = kardex_entries.scalars().all()

        producto = await db.execute(
            select(Producto)
            .where(Producto.id_producto == detalle.id_producto)
            .with_for_update()
        )
        prod = producto.scalar_one_or_none()

        for entry in entries:
            cantidad_restaurar = abs(entry.cantidad)
            if entry.id_lote:
                lote_result = await db.execute(
                    select(Lote).where(Lote.id_lote == entry.id_lote).with_for_update()
                )
                lote_recuperado = lote_result.scalar_one_or_none()
                if lote_recuperado:
                    lote_recuperado.stock_actual += cantidad_restaurar
                    if lote_recuperado.estado == EstadoLote.AGOTADO and (
                        lote_recuperado.fecha_vencimiento is None
                        or lote_recuperado.fecha_vencimiento > ahora
                    ):
                        lote_recuperado.estado = EstadoLote.ACTIVO
                await kardex_service.registrar_movimiento(
                    db,
                    id_producto=detalle.id_producto,
                    id_usuario=id_usuario,
                    tipo_movimiento=TipoMovimientoKardex.AJUSTE,
                    cantidad=cantidad_restaurar,
                    id_lote=entry.id_lote,
                    id_detalle=detalle.id_detalle,
                    justificacion=f"Anulacion venta #{id_venta}: {justificacion}",
                )
            if prod:
                prod.stock_actual += cantidad_restaurar

        if not entries:
            await kardex_service.registrar_movimiento(
                db,
                id_producto=detalle.id_producto,
                id_usuario=id_usuario,
                tipo_movimiento=TipoMovimientoKardex.AJUSTE,
                cantidad=detalle.cantidad,
                id_detalle=detalle.id_detalle,
                justificacion=f"Anulacion venta #{id_venta}: {justificacion}",
            )

    if venta.puntos_ganados > 0 or venta.puntos_utilizados > 0:
        cliente_result = await db.execute(
            select(Cliente)
            .where(Cliente.id_cliente == venta.id_cliente)
            .with_for_update()
        )
        cliente = cliente_result.scalar_one_or_none()
        if cliente:
            if venta.puntos_ganados > 0:
                cliente.puntos_actuales -= venta.puntos_ganados
                db.add(
                    MovimientoPuntos(
                        id_cliente=venta.id_cliente,
                        id_usuario=id_usuario,
                        id_venta=venta.id_venta,
                        tipo_movimiento=TipoMovimientoPuntos.REVERSO,
                        cantidad=-venta.puntos_ganados,
                        saldo_puntos_resultante=cliente.puntos_actuales,
                        justificacion=f"Reverso por anulacion de venta #{id_venta}",
                    )
                )
            if venta.puntos_utilizados > 0:
                cliente.puntos_actuales += venta.puntos_utilizados
                db.add(
                    MovimientoPuntos(
                        id_cliente=venta.id_cliente,
                        id_usuario=id_usuario,
                        id_venta=venta.id_venta,
                        tipo_movimiento=TipoMovimientoPuntos.REVERSO,
                        cantidad=venta.puntos_utilizados,
                        saldo_puntos_resultante=cliente.puntos_actuales,
                        justificacion=f"Devolucion puntos canjeados por anulacion venta #{id_venta}",
                    )
                )

    # Determinar el turno de caja para registrar el reverso de efectivo
    turno_anulacion = None
    
    # 1. Intentar con el turno activo del usuario que realiza la anulación
    turno_actual = await db.execute(
        select(TurnoCaja).where(
            TurnoCaja.id_usuario == id_usuario,
            TurnoCaja.estado == EstadoTurno.ABIERTO,
        )
    )
    turno_anulacion = turno_actual.scalar_one_or_none()
    
    # 2. Si no tiene, intentar buscar un turno activo en la caja física original de la venta
    if not turno_anulacion and venta.id_turno:
        original_shift = await db.execute(
            select(TurnoCaja).where(TurnoCaja.id_turno == venta.id_turno)
        )
        orig = original_shift.scalar_one_or_none()
        if orig:
            active_drawer_shift = await db.execute(
                select(TurnoCaja).where(
                    TurnoCaja.id_caja == orig.id_caja,
                    TurnoCaja.estado == EstadoTurno.ABIERTO
                )
            )
            turno_anulacion = active_drawer_shift.scalar_one_or_none()
            
    # 3. Fallback: Intentar con el turno activo del cajero original de la venta
    if not turno_anulacion:
        cashier_shift = await db.execute(
            select(TurnoCaja).where(
                TurnoCaja.id_usuario == venta.id_usuario_cajero,
                TurnoCaja.estado == EstadoTurno.ABIERTO
            )
        )
        turno_anulacion = cashier_shift.scalar_one_or_none()

    if not turno_anulacion:
        raise BusinessError(
            "No se puede registrar el reverso de efectivo de la anulación. "
            "La caja física original no cuenta con un turno abierto y el usuario no tiene un turno activo."
        )

    movimiento_reverso = MovimientoCaja(
        id_turno=turno_anulacion.id_turno,
        tipo=TipoMovimientoCaja.EGRESO,
        monto=venta.total,
        descripcion=f"Anulacion venta #{id_venta}: {justificacion}",
    )
    db.add(movimiento_reverso)

    historial = HistorialEstadoVenta(
        id_venta=venta.id_venta,
        estado=EstadoVenta.ANULADO,
        id_usuario=id_usuario,
    )
    db.add(historial)

    log = LogSistema(
        id_usuario=id_usuario,
        modulo="ventas",
        accion="ANULAR_VENTA",
        detalle=f"Venta #{id_venta} anulada: {justificacion}",
    )
    db.add(log)

    await db.commit()
    return await obtener_venta_completa(db, venta.id_venta)


async def listar_pagos_venta(db: AsyncSession, id_venta: int) -> list[MetodoPago]:
    venta = await obtener_venta_completa(db, id_venta)
    return list(venta.metodos_pago)


async def _validar_turno_abierto(db: AsyncSession, id_usuario: int) -> TurnoCaja:
    result = await db.execute(
        select(TurnoCaja)
        .options(selectinload(TurnoCaja.caja))
        .where(
            TurnoCaja.id_usuario == id_usuario,
            TurnoCaja.estado == EstadoTurno.ABIERTO,
        )
        .with_for_update()
    )
    turno = result.scalar_one_or_none()
    if not turno:
        raise BusinessError("No hay turno de caja abierto")
    return turno


async def _validar_cliente(db: AsyncSession, id_cliente: int) -> Cliente:
    result = await db.execute(
        select(Cliente)
        .where(
            Cliente.id_cliente == id_cliente,
            Cliente.is_deleted == False,
        )
        .with_for_update()
    )
    cliente = result.scalar_one_or_none()
    if not cliente:
        raise BusinessError("Cliente no encontrado")
    return cliente


async def _obtener_config_recompensas(
    db: AsyncSession,
) -> ConfiguracionRecompensas | None:
    result = await db.execute(
        select(ConfiguracionRecompensas).where(ConfiguracionRecompensas.estado == True)
    )
    return result.scalar_one_or_none()


async def _validar_stock_global(db: AsyncSession, detalles: list) -> None:
    for detalle_data in detalles:
        result = await db.execute(
            select(func.coalesce(func.sum(Lote.stock_actual), 0)).where(
                Lote.id_producto == detalle_data.id_producto,
                Lote.is_deleted == False,
                Lote.estado == EstadoLote.ACTIVO,
                Lote.stock_actual > 0,
                Lote.fecha_vencimiento > func.now(),
            )
        )
        disponible = result.scalar() or 0
        if disponible < detalle_data.cantidad:
            raise BusinessError(
                f"Stock insuficiente para producto {detalle_data.id_producto} "
                f"(disponible: {disponible})"
            )


async def _descontar_lotes_fefo(
    db: AsyncSession, detalle: DetalleVenta, id_usuario: int
) -> None:
    result = await db.execute(
        select(Lote)
        .where(
            Lote.id_producto == detalle.id_producto,
            Lote.is_deleted == False,
            Lote.estado == EstadoLote.ACTIVO,
            Lote.stock_actual > 0,
            Lote.fecha_vencimiento > func.now(),
        )
        .order_by(Lote.fecha_vencimiento.asc())
        .with_for_update()
    )
    lotes = result.scalars().all()

    producto_result = await db.execute(
        select(Producto)
        .where(Producto.id_producto == detalle.id_producto)
        .with_for_update()
    )
    producto = producto_result.scalar_one_or_none()

    pendiente = detalle.cantidad
    for lote in lotes:
        if pendiente <= 0:
            break
        consumir = min(lote.stock_actual, pendiente)
        lote.stock_actual -= consumir
        if producto:
            producto.stock_actual -= consumir
        pendiente -= consumir

        if lote.stock_actual == 0:
            lote.estado = EstadoLote.AGOTADO

        await kardex_service.registrar_movimiento(
            db,
            id_producto=detalle.id_producto,
            id_usuario=id_usuario,
            tipo_movimiento=TipoMovimientoKardex.VENTA,
            cantidad=-consumir,
            id_lote=lote.id_lote,
            id_detalle=detalle.id_detalle,
        )

    if pendiente > 0:
        raise BusinessError(f"Stock insuficiente para producto {detalle.id_producto}")


async def _generar_documento(
    db: AsyncSession, venta: Venta, cliente: Cliente, tipo_documento: str
) -> Documento:
    if tipo_documento == TipoDocumentoFiscal.FACTURA.value:
        serie = "F001"
    else:
        serie = "B001"

    await db.execute(
        select(Documento).where(Documento.numero_serie == serie).with_for_update()
    )

    result = await db.execute(
        select(func.max(Documento.numero_correlativo)).where(
            Documento.numero_serie == serie
        )
    )
    max_corr = result.scalar()
    siguiente = int(max_corr) + 1 if max_corr else 1
    correlativo = str(siguiente).zfill(8)

    nombre = f"{cliente.nombres} {cliente.apellido_paterno} {cliente.apellido_materno}".strip()

    return Documento(
        id_venta=venta.id_venta,
        tipo_documento=tipo_documento,
        numero_serie=serie,
        numero_correlativo=correlativo,
        receptor_numero=cliente.numero_documento,
        receptor_nombre=nombre,
        receptor_direccion=cliente.direccion,
    )


async def _acumular_puntos(
    db: AsyncSession,
    venta: Venta,
    cliente: Cliente,
    config: ConfiguracionRecompensas,
    id_usuario: int,
    base_calculo: Decimal | None = None,
) -> int:
    monto_base = base_calculo if base_calculo is not None else venta.total
    tasa = float(config.tasa_conversion)
    puntos = int(float(monto_base) * tasa)

    if puntos <= 0:
        return 0

    futuros_puntos = cliente.puntos_actuales + puntos
    if futuros_puntos > config.limite_puntos_billetera:
        puntos = config.limite_puntos_billetera - cliente.puntos_actuales
        if puntos < 0:
            puntos = 0

    if puntos > 0:
        cliente.puntos_actuales += puntos
        fecha_exp = datetime.utcnow() + timedelta(days=config.dias_expiracion)
        mov = MovimientoPuntos(
            id_cliente=cliente.id_cliente,
            id_usuario=id_usuario,
            id_venta=venta.id_venta,
            id_config=config.id_config,
            tipo_movimiento=TipoMovimientoPuntos.ACUMULACION,
            cantidad=puntos,
            saldo_puntos_resultante=cliente.puntos_actuales,
            fecha_expiracion=fecha_exp,
        )
        db.add(mov)

    return puntos


async def _calcular_canje_puntos(
    db: AsyncSession, cliente: Cliente, puntos_solicitados: int
) -> tuple[int, Decimal]:
    config = await _obtener_config_recompensas(db)
    if not config:
        raise BusinessError("Sistema de recompensas no configurado")

    if cliente.puntos_actuales <= 0:
        raise BusinessError("Cliente sin puntos disponibles")

    if puntos_solicitados > cliente.puntos_actuales:
        raise BusinessError(
            f"Puntos insuficientes. Disponibles: {cliente.puntos_actuales}"
        )

    descuento = Decimal(str(puntos_solicitados * float(config.tasa_conversion)))
    return puntos_solicitados, descuento


async def _registrar_canje_puntos(
    db: AsyncSession,
    venta: Venta,
    cliente: Cliente,
    puntos: int,
    id_usuario: int,
) -> None:
    mov = MovimientoPuntos(
        id_cliente=cliente.id_cliente,
        id_usuario=id_usuario,
        id_venta=venta.id_venta,
        tipo_movimiento=TipoMovimientoPuntos.CANJE,
        cantidad=-puntos,
        saldo_puntos_resultante=cliente.puntos_actuales,
        justificacion=f"Canje en venta #{venta.id_venta}",
    )
    db.add(mov)
