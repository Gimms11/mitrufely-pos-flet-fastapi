import pytest
from decimal import Decimal
from datetime import datetime, timedelta
from sqlalchemy import select, func
from app.models.roles import Rol
from app.models.usuarios import Usuario
from app.models.clientes import Cliente
from app.models.categorias import Categoria
from app.models.productos import Producto
from app.models.lotes import Lote
from app.models.cajas import Caja
from app.models.turnos_caja import TurnoCaja
from app.models.movimientos_caja import MovimientoCaja
from app.models.movimientos_puntos import MovimientoPuntos
from app.models.configuracion_recompensas import ConfiguracionRecompensas
from app.models.kardex_inventario import KardexInventario
from app.models.ventas import Venta
from app.models.logs_sistema import LogSistema
from app.models.documentos import Documento
from app.models.enums import (
    EstadoLote,
    EstadoVenta,
    EstadoTurno,
    TipoMovimientoKardex,
    TipoMovimientoCaja,
    TipoMovimientoPuntos,
    TipoDocumentoCliente,
    TipoDocumentoFiscal,
)
from app.core.security import hash_password
from app.schemas.ventas import VentaCreate, DetalleVentaCreate, MetodoPagoCreate
from app.services import venta_service, lote_service
from app.core.exceptions import BusinessError, NotFoundError


async def _setup_base(db):
    roles = {}
    for name in ["admin", "cajero", "almacen"]:
        result = await db.execute(select(Rol).where(Rol.nombre == name))
        rol = result.scalar_one_or_none()
        if not rol:
            rol = Rol(nombre=name)
            db.add(rol)
            await db.flush()
        roles[name] = rol

    result = await db.execute(select(Usuario).where(Usuario.email == "cajero@test.com"))
    cajero = result.scalar_one_or_none()
    if not cajero:
        cajero = Usuario(
            id_rol=roles["cajero"].id_rol,
            nombres="Cajero",
            apellidos="Test",
            email="cajero@test.com",
            password_hash=hash_password("test123"),
            estado=True,
        )
        db.add(cajero)
        await db.flush()

    result = await db.execute(select(Usuario).where(Usuario.email == "admin@test.com"))
    admin = result.scalar_one_or_none()
    if not admin:
        admin = Usuario(
            id_rol=roles["admin"].id_rol,
            nombres="Admin",
            apellidos="Test",
            email="admin@test.com",
            password_hash=hash_password("test123"),
            estado=True,
        )
        db.add(admin)
        await db.flush()

    result = await db.execute(
        select(Cliente).where(Cliente.numero_documento == "72720455")
    )
    cliente = result.scalar_one_or_none()
    if not cliente:
        cliente = Cliente(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="72720455",
            nombres="Albert",
            apellido_paterno="Garayar",
            apellido_materno="Munive",
        )
        db.add(cliente)
        await db.flush()

    result = await db.execute(select(Categoria).where(Categoria.nombre == "Tortas"))
    cat = result.scalar_one_or_none()
    if not cat:
        cat = Categoria(nombre="Tortas", descripcion="Tortas y pasteles")
        db.add(cat)
        await db.flush()

    result = await db.execute(
        select(Producto).where(Producto.nombre == "Torta Chocolate")
    )
    prod = result.scalar_one_or_none()
    if not prod:
        prod = Producto(
            id_categoria=cat.id_categoria,
            nombre="Torta Chocolate",
            precio=Decimal("50.00"),
            stock_actual=0,
            stock_minimo=5,
            estado=True,
        )
        db.add(prod)
        await db.flush()

    result = await db.execute(select(Caja).where(Caja.nombre == "Caja Principal"))
    caja = result.scalar_one_or_none()
    if not caja:
        caja = Caja(nombre="Caja Principal", estado=True)
        db.add(caja)
        await db.flush()

    result = await db.execute(
        select(ConfiguracionRecompensas).where(ConfiguracionRecompensas.estado == True)
    )
    config = result.scalar_one_or_none()
    if not config:
        config = ConfiguracionRecompensas(
            tasa_conversion=Decimal("0.05"),
            limite_puntos_billetera=10000,
            dias_expiracion=365,
            estado=True,
        )
        db.add(config)
        await db.flush()

    return {
        "roles": roles,
        "cajero": cajero,
        "admin": admin,
        "cliente": cliente,
        "categoria": cat,
        "producto": prod,
        "caja": caja,
        "config": config,
    }


async def _abrir_turno(db, cajero, caja):
    result = await db.execute(
        select(TurnoCaja).where(
            TurnoCaja.id_usuario == cajero.id_usuario,
            TurnoCaja.estado == EstadoTurno.ABIERTO,
        )
    )
    turno = result.scalar_one_or_none()
    if not turno:
        turno = TurnoCaja(
            id_caja=caja.id_caja,
            id_usuario=cajero.id_usuario,
            saldo_inicial=Decimal("200.00"),
            estado=EstadoTurno.ABIERTO,
        )
        db.add(turno)
        await db.flush()
    return turno


async def _crear_lotes_para_fefo(db, producto, cantidades_vencimientos):
    lotes = []
    for cantidad, dias in cantidades_vencimientos:
        lote = Lote(
            id_producto=producto.id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=dias),
            cantidad_inicial=cantidad,
            stock_actual=cantidad,
            estado=EstadoLote.ACTIVO,
        )
        db.add(lote)
        await db.flush()
        lotes.append(lote)
        producto.stock_actual += cantidad
    return lotes


class TestFEFO:
    @pytest.mark.asyncio
    async def test_fefo_un_lote(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=5,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("295.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta is not None
        assert venta.total == Decimal("295.00")

        lote = await db.execute(
            select(Lote).where(Lote.id_producto == base["producto"].id_producto)
        )
        lote = lote.scalar_one()
        assert lote.stock_actual == 5

    @pytest.mark.asyncio
    async def test_fefo_multi_lote_3_4_1(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        lotes = await _crear_lotes_para_fefo(
            db, base["producto"], [(3, 10), (4, 15), (10, 25)]
        )
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=8,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("472.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta is not None

        lote_a = await db.execute(select(Lote).where(Lote.id_lote == lotes[0].id_lote))
        lote_a = lote_a.scalar_one()
        assert lote_a.stock_actual == 0
        assert lote_a.estado == EstadoLote.AGOTADO

        lote_b = await db.execute(select(Lote).where(Lote.id_lote == lotes[1].id_lote))
        lote_b = lote_b.scalar_one()
        assert lote_b.stock_actual == 0
        assert lote_b.estado == EstadoLote.AGOTADO

        lote_c = await db.execute(select(Lote).where(Lote.id_lote == lotes[2].id_lote))
        lote_c = lote_c.scalar_one()
        assert lote_c.stock_actual == 9

        kardex_count = await db.execute(
            select(func.count(KardexInventario.id_movimiento)).where(
                KardexInventario.id_producto == base["producto"].id_producto,
                KardexInventario.tipo_movimiento == TipoMovimientoKardex.VENTA,
            )
        )
        assert kardex_count.scalar() == 3

    @pytest.mark.asyncio
    async def test_fefo_lote_agotado_ignorado(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        lote_agotado = Lote(
            id_producto=base["producto"].id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=5),
            cantidad_inicial=5,
            stock_actual=0,
            estado=EstadoLote.AGOTADO,
        )
        db.add(lote_agotado)
        lote_activo = Lote(
            id_producto=base["producto"].id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=10),
            cantidad_inicial=10,
            stock_actual=10,
            estado=EstadoLote.ACTIVO,
        )
        db.add(lote_activo)
        base["producto"].stock_actual = 10
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=8,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("472.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta is not None
        assert lote_activo.stock_actual == 2
        assert lote_agotado.stock_actual == 0

    @pytest.mark.asyncio
    async def test_fefo_lote_eliminado_ignorado(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        lote_eliminado = Lote(
            id_producto=base["producto"].id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=5),
            cantidad_inicial=5,
            stock_actual=5,
            estado=EstadoLote.ACTIVO,
            is_deleted=True,
        )
        db.add(lote_eliminado)
        lote_activo = Lote(
            id_producto=base["producto"].id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=10),
            cantidad_inicial=10,
            stock_actual=10,
            estado=EstadoLote.ACTIVO,
        )
        db.add(lote_activo)
        base["producto"].stock_actual = 15
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=8,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("472.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta is not None
        assert lote_activo.stock_actual == 2
        assert lote_eliminado.stock_actual == 5

    @pytest.mark.asyncio
    async def test_stock_insuficiente_rechaza(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(3, 10)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=10,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("590.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        with pytest.raises(BusinessError, match="Stock insuficiente"):
            await venta_service.crear_venta(db, data, base["cajero"].id_usuario)


class TestCrearVenta:
    @pytest.mark.asyncio
    async def test_crear_venta_simple(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=2,
                    precio_unitario=Decimal("45.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("106.20"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta.id_venta is not None
        assert venta.estado == EstadoVenta.PAGADO
        assert venta.subtotal_productos == Decimal("90.00")
        assert venta.total_igv == Decimal("16.20")
        assert venta.total == Decimal("106.20")
        assert len(venta.detalles) == 1
        assert len(venta.metodos_pago) == 1
        assert venta.cliente is not None
        assert venta.cajero is not None

    @pytest.mark.asyncio
    async def test_crear_venta_multi_pago(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=2,
                    precio_unitario=Decimal("45.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("60.00")),
                MetodoPagoCreate(
                    tipo_pago="YAPE",
                    monto=Decimal("46.20"),
                    numero_operacion="912345678",
                ),
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert len(venta.metodos_pago) == 2
        assert venta.metodos_pago[0].tipo_pago == "EFECTIVO"
        assert venta.metodos_pago[1].tipo_pago == "YAPE"
        assert venta.metodos_pago[1].numero_operacion == "912345678"

    @pytest.mark.asyncio
    async def test_crear_venta_con_puntos(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        base["cliente"].puntos_actuales = 200
        await db.commit()

        subtotal = Decimal("100.00")
        igv = Decimal("18.00")
        total_antes = subtotal + igv
        descuento_50_pts = Decimal("2.50")
        total_final = total_antes - descuento_50_pts

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=2,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[MetodoPagoCreate(tipo_pago="EFECTIVO", monto=total_final)],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
            usar_puntos=50,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta.puntos_utilizados == 50
        assert venta.total == total_final

        puntos_esperados = int(float(total_antes) * 0.05)
        assert venta.puntos_ganados == puntos_esperados

        cliente = await db.execute(
            select(Cliente).where(Cliente.id_cliente == base["cliente"].id_cliente)
        )
        cliente = cliente.scalar_one()
        assert cliente.puntos_actuales == 200 - 50 + puntos_esperados

    @pytest.mark.asyncio
    async def test_factura_no_acumula_puntos(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        base["cliente"].numero_documento = "10727204551"
        base["cliente"].puntos_actuales = 0
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=2,
                    precio_unitario=Decimal("45.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("106.20"))
            ],
            tipo_documento=TipoDocumentoFiscal.FACTURA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta.puntos_ganados == 0
        assert venta.documento.tipo_documento == TipoDocumentoFiscal.FACTURA
        assert venta.documento.numero_serie == "F001"

    @pytest.mark.asyncio
    async def test_genera_kardex_por_lote(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        lotes = await _crear_lotes_para_fefo(db, base["producto"], [(3, 10), (7, 20)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=6,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("354.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

        kardex = await db.execute(
            select(KardexInventario).where(
                KardexInventario.id_detalle.in_([d.id_detalle for d in venta.detalles]),
                KardexInventario.tipo_movimiento == TipoMovimientoKardex.VENTA,
            )
        )
        entries = kardex.scalars().all()
        assert len(entries) == 2
        assert abs(entries[0].cantidad) == 3
        assert abs(entries[1].cantidad) == 3
        assert entries[0].id_lote == lotes[0].id_lote
        assert entries[1].id_lote == lotes[1].id_lote

    @pytest.mark.asyncio
    async def test_genera_movimiento_caja(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=1,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("59.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

        mov = await db.execute(
            select(MovimientoCaja).where(
                MovimientoCaja.id_turno.in_(
                    select(TurnoCaja.id_turno).where(
                        TurnoCaja.id_usuario == base["cajero"].id_usuario
                    )
                ),
                MovimientoCaja.tipo == TipoMovimientoCaja.INGRESO,
            )
        )
        movs = mov.scalars().all()
        assert len(movs) >= 1
        assert movs[-1].monto == Decimal("59.00")
        assert f"Venta #{venta.id_venta}" in movs[-1].descripcion

    @pytest.mark.asyncio
    async def test_genera_documento_y_correlativo(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=1,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("59.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta.documento is not None
        assert venta.documento.numero_serie == "B001"
        assert venta.documento.tipo_documento == TipoDocumentoFiscal.BOLETA
        assert venta.documento.receptor_numero == "72720455"

    @pytest.mark.asyncio
    async def test_genera_log(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=1,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("59.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

        log = await db.execute(
            select(LogSistema).where(
                LogSistema.modulo == "ventas",
                LogSistema.accion == "CREAR_VENTA",
            )
        )
        logs = log.scalars().all()
        assert len(logs) >= 1
        assert f"Venta #{venta.id_venta}" in logs[-1].detalle

    @pytest.mark.asyncio
    async def test_sin_turno_rechaza(self, db):
        base = await _setup_base(db)
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=1,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("59.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        with pytest.raises(BusinessError, match="No hay turno de caja abierto"):
            await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

    @pytest.mark.asyncio
    async def test_pagos_no_cubren_rechaza(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=2,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("50.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        with pytest.raises(BusinessError, match="no cubre el total"):
            await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

    @pytest.mark.asyncio
    async def test_cliente_no_encontrado_rechaza(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await db.commit()

        data = VentaCreate(
            id_cliente=99999,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=1,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("59.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        with pytest.raises(BusinessError, match="Cliente no encontrado"):
            await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

    @pytest.mark.asyncio
    async def test_actualiza_stock_producto(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        stock_antes = base["producto"].stock_actual

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=3,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("177.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

        prod = await db.execute(
            select(Producto).where(Producto.id_producto == base["producto"].id_producto)
        )
        prod = prod.scalar_one()
        assert prod.stock_actual == stock_antes - 3

    @pytest.mark.asyncio
    async def test_limite_billetera_puntos(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(100, 30)])
        base["cliente"].puntos_actuales = 9995
        base["config"].limite_puntos_billetera = 10000
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=3,
                    precio_unitario=Decimal("100.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("354.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert venta.puntos_ganados == 5

        c = await db.execute(
            select(Cliente).where(Cliente.id_cliente == base["cliente"].id_cliente)
        )
        assert c.scalar_one().puntos_actuales == 10000

    @pytest.mark.asyncio
    async def test_varios_productos_en_venta(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])

        prod2 = Producto(
            id_categoria=base["categoria"].id_categoria,
            nombre="Cupcake Vainilla",
            precio=Decimal("15.00"),
            stock_actual=0,
            stock_minimo=5,
            estado=True,
        )
        db.add(prod2)
        await db.flush()
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await _crear_lotes_para_fefo(db, prod2, [(20, 15)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=2,
                    precio_unitario=Decimal("50.00"),
                ),
                DetalleVentaCreate(
                    id_producto=prod2.id_producto,
                    cantidad=3,
                    precio_unitario=Decimal("15.00"),
                ),
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("171.10"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        assert len(venta.detalles) == 2
        assert venta.total == Decimal("171.10")


class TestAnularVenta:
    @pytest.mark.asyncio
    async def _crear_venta_para_anular(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        lotes = await _crear_lotes_para_fefo(db, base["producto"], [(3, 10), (7, 20)])
        base["cliente"].puntos_actuales = 500
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=8,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("472.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)
        return base, venta

    @pytest.mark.asyncio
    async def test_anular_revierte_stock_producto(self, db):
        base, venta = await self._crear_venta_para_anular(db)
        stock_antes_anular = base["producto"].stock_actual

        await venta_service.anular_venta(
            db, venta.id_venta, "test", base["admin"].id_usuario
        )

        prod = await db.execute(
            select(Producto).where(Producto.id_producto == base["producto"].id_producto)
        )
        prod = prod.scalar_one()
        assert prod.stock_actual == stock_antes_anular + 8
        assert prod.stock_actual == 10

    @pytest.mark.asyncio
    async def test_anular_revierte_stock_lotes(self, db):
        base, venta = await self._crear_venta_para_anular(db)

        await venta_service.anular_venta(
            db, venta.id_venta, "test", base["admin"].id_usuario
        )

        lotes = await db.execute(
            select(Lote)
            .where(Lote.id_producto == base["producto"].id_producto)
            .order_by(Lote.fecha_vencimiento.asc())
        )
        lotes = lotes.scalars().all()
        assert lotes[0].stock_actual == 3
        assert lotes[0].estado == EstadoLote.ACTIVO
        assert lotes[1].stock_actual == 7

    @pytest.mark.asyncio
    async def test_anular_revierte_puntos_ganados(self, db):
        base, venta = await self._crear_venta_para_anular(db)
        puntos_ganados = venta.puntos_ganados
        assert puntos_ganados > 0

        await venta_service.anular_venta(
            db, venta.id_venta, "test", base["admin"].id_usuario
        )

        c = await db.execute(
            select(Cliente).where(Cliente.id_cliente == base["cliente"].id_cliente)
        )
        c = c.scalar_one()
        assert c.puntos_actuales == 500

    @pytest.mark.asyncio
    async def test_anular_revierte_puntos_canjeados(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        base["cliente"].puntos_actuales = 500
        await db.commit()

        subtotal = Decimal("200.00")
        igv = Decimal("36.00")
        total_antes = subtotal + igv
        descuento_100_pts = Decimal("5.00")

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=4,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(
                    tipo_pago="EFECTIVO", monto=total_antes - descuento_100_pts
                )
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
            usar_puntos=100,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

        c = await db.execute(
            select(Cliente).where(Cliente.id_cliente == base["cliente"].id_cliente)
        )
        assert c.scalar_one().puntos_actuales != 500

        await venta_service.anular_venta(
            db, venta.id_venta, "test", base["admin"].id_usuario
        )

        c = await db.execute(
            select(Cliente).where(Cliente.id_cliente == base["cliente"].id_cliente)
        )
        c = c.scalar_one()
        assert c.puntos_actuales == 500

        reversos = await db.execute(
            select(func.count(MovimientoPuntos.id_movimiento_punto)).where(
                MovimientoPuntos.id_venta == venta.id_venta,
                MovimientoPuntos.tipo_movimiento == TipoMovimientoPuntos.REVERSO,
            )
        )
        assert reversos.scalar() == 2

    @pytest.mark.asyncio
    async def test_anular_genera_kardex_ajuste(self, db):
        base, venta = await self._crear_venta_para_anular(db)

        await venta_service.anular_venta(
            db, venta.id_venta, "test", base["admin"].id_usuario
        )

        ajustes = await db.execute(
            select(KardexInventario).where(
                KardexInventario.tipo_movimiento == TipoMovimientoKardex.AJUSTE,
                KardexInventario.justificacion.contains(f"venta #{venta.id_venta}"),
            )
        )
        ajustes = ajustes.scalars().all()
        assert len(ajustes) >= 2
        total_restaurado = sum(abs(a.cantidad) for a in ajustes)
        assert total_restaurado == 8

    @pytest.mark.asyncio
    async def test_anular_genera_movimiento_caja_egreso(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=1,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("59.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        venta = await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

        await _abrir_turno(db, base["admin"], base["caja"])

        await venta_service.anular_venta(
            db, venta.id_venta, "test", base["admin"].id_usuario
        )

        egresos = await db.execute(
            select(MovimientoCaja).where(
                MovimientoCaja.tipo == TipoMovimientoCaja.EGRESO,
                MovimientoCaja.descripcion.contains(f"venta #{venta.id_venta}"),
            )
        )
        egresos = egresos.scalars().all()
        assert len(egresos) >= 1
        assert egresos[-1].monto == Decimal("59.00")

    @pytest.mark.asyncio
    async def test_anular_doble_no_permitida(self, db):
        base, venta = await self._crear_venta_para_anular(db)

        await venta_service.anular_venta(
            db, venta.id_venta, "first", base["admin"].id_usuario
        )

        with pytest.raises(
            BusinessError, match="Solo se pueden anular ventas en estado PAGADO"
        ):
            await venta_service.anular_venta(
                db, venta.id_venta, "second", base["admin"].id_usuario
            )

    @pytest.mark.asyncio
    async def test_anular_genera_log(self, db):
        base, venta = await self._crear_venta_para_anular(db)

        await venta_service.anular_venta(
            db, venta.id_venta, "test log", base["admin"].id_usuario
        )

        log = await db.execute(
            select(LogSistema).where(
                LogSistema.accion == "ANULAR_VENTA",
                LogSistema.detalle.contains(f"#{venta.id_venta}"),
            )
        )
        logs = log.scalars().all()
        assert len(logs) >= 1
        assert "test log" in logs[-1].detalle

    @pytest.mark.asyncio
    async def test_anular_cambia_estado_venta(self, db):
        base, venta = await self._crear_venta_para_anular(db)

        await venta_service.anular_venta(
            db, venta.id_venta, "test", base["admin"].id_usuario
        )

        v = await db.execute(select(Venta).where(Venta.id_venta == venta.id_venta))
        v = v.scalar_one()
        assert v.estado == EstadoVenta.ANULADO
        assert v.estado_pago.value == "PENDIENTE"


class TestAtomicidad:
    @pytest.mark.asyncio
    async def test_venta_sin_stock_no_crea_registros(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=5,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("295.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        with pytest.raises(BusinessError):
            await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

        count_ventas = await db.execute(select(func.count(Venta.id_venta)))
        assert count_ventas.scalar() == 0

        count_kardex = await db.execute(
            select(func.count(KardexInventario.id_movimiento))
        )
        assert count_kardex.scalar() == 0

        count_caja = await db.execute(
            select(func.count(MovimientoCaja.id_movimiento_caja))
        )
        assert count_caja.scalar() == 0

        count_logs = await db.execute(select(func.count(LogSistema.id_log)))
        assert count_logs.scalar() == 0

    @pytest.mark.asyncio
    async def test_venta_sin_pagos_suficientes_no_crea_registros(self, db):
        base = await _setup_base(db)
        await _abrir_turno(db, base["cajero"], base["caja"])
        await _crear_lotes_para_fefo(db, base["producto"], [(10, 30)])
        await db.commit()

        data = VentaCreate(
            id_cliente=base["cliente"].id_cliente,
            tipo_entrega="TIENDA",
            detalles=[
                DetalleVentaCreate(
                    id_producto=base["producto"].id_producto,
                    cantidad=2,
                    precio_unitario=Decimal("50.00"),
                )
            ],
            metodos_pago=[
                MetodoPagoCreate(tipo_pago="EFECTIVO", monto=Decimal("10.00"))
            ],
            tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        )
        with pytest.raises(BusinessError):
            await venta_service.crear_venta(db, data, base["cajero"].id_usuario)

        count_ventas = await db.execute(select(func.count(Venta.id_venta)))
        assert count_ventas.scalar() == 0
