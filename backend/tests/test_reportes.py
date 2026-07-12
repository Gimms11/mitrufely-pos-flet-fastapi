import pytest
from datetime import datetime, timedelta, date
from decimal import Decimal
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
from app.models.ventas import Venta
from app.models.logs_sistema import LogSistema
from app.models.enums import (
    EstadoLote,
    EstadoTurno,
    EstadoVenta,
    TipoMovimientoCaja,
    TipoMovimientoPuntos,
    TipoDocumentoCliente,
    TipoDocumentoFiscal,
)
from app.core.security import hash_password
from app.schemas.ventas import VentaCreate, DetalleVentaCreate, MetodoPagoCreate
from app.services import venta_service, reportes_service, logs_service


async def _setup_full(db):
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

    result = await db.execute(
        select(Cliente).where(Cliente.numero_documento == "88888888")
    )
    cliente2 = result.scalar_one_or_none()
    if not cliente2:
        cliente2 = Cliente(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="88888888",
            nombres="Maria",
            apellido_paterno="Lopez",
            apellido_materno="Diaz",
        )
        db.add(cliente2)
        await db.flush()

    result = await db.execute(select(Categoria).where(Categoria.nombre == "Tortas"))
    cat = result.scalar_one_or_none()
    if not cat:
        cat = Categoria(nombre="Tortas", descripcion="Tortas y pasteles")
        db.add(cat)
        await db.flush()

    result = await db.execute(select(Producto).where(Producto.nombre == "Torta Choc"))
    prod = result.scalar_one_or_none()
    if not prod:
        prod = Producto(
            id_categoria=cat.id_categoria,
            nombre="Torta Choc",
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

    turno = TurnoCaja(
        id_caja=caja.id_caja,
        id_usuario=cajero.id_usuario,
        saldo_inicial=Decimal("200.00"),
        estado=EstadoTurno.ABIERTO,
    )
    db.add(turno)
    await db.flush()

    lote1 = Lote(
        id_producto=prod.id_producto,
        fecha_vencimiento=datetime.utcnow() + timedelta(days=30),
        cantidad_inicial=20,
        stock_actual=20,
        estado=EstadoLote.ACTIVO,
    )
    db.add(lote1)
    prod.stock_actual = 20

    lote2 = Lote(
        id_producto=prod.id_producto,
        fecha_vencimiento=datetime.utcnow() + timedelta(days=60),
        cantidad_inicial=10,
        stock_actual=10,
        estado=EstadoLote.ACTIVO,
    )
    db.add(lote2)
    prod.stock_actual += 10

    await db.commit()

    return {
        "roles": roles,
        "cajero": cajero,
        "cliente": cliente,
        "cliente2": cliente2,
        "categoria": cat,
        "producto": prod,
        "caja": caja,
        "config": config,
        "turno": turno,
        "lote1": lote1,
        "lote2": lote2,
    }


async def _crear_venta_test(db, base, producto, cantidad, precio, total, usar_puntos=0):
    data = VentaCreate(
        id_cliente=base["cliente"].id_cliente,
        tipo_entrega="TIENDA",
        detalles=[
            DetalleVentaCreate(
                id_producto=producto.id_producto,
                cantidad=cantidad,
                precio_unitario=precio,
            )
        ],
        metodos_pago=[MetodoPagoCreate(tipo_pago="EFECTIVO", monto=total)],
        tipo_documento=TipoDocumentoFiscal.BOLETA.value,
        usar_puntos=usar_puntos,
    )
    return await venta_service.crear_venta(db, data, base["cajero"].id_usuario)


class TestReportesService:
    @pytest.mark.asyncio
    async def test_reporte_ventas_producto(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 5, Decimal("50.00"), Decimal("295.00")
        )
        await _crear_venta_test(
            db, base, base["producto"], 3, Decimal("50.00"), Decimal("177.00")
        )

        result = await reportes_service.reporte_ventas(db, agrupar_por="producto")
        assert len(result) >= 1
        assert result[0]["cantidad_vendida"] == 8
        assert result[0]["ventas_count"] == 2

    @pytest.mark.asyncio
    async def test_reporte_ventas_categoria(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 2, Decimal("50.00"), Decimal("118.00")
        )

        result = await reportes_service.reporte_ventas(db, agrupar_por="categoria")
        assert len(result) >= 1
        assert result[0]["categoria"] == "Tortas"

    @pytest.mark.asyncio
    async def test_reporte_ventas_dia(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 1, Decimal("50.00"), Decimal("59.00")
        )

        hoy = datetime.utcnow().date()
        result = await reportes_service.reporte_ventas(
            db, fecha_desde=hoy, fecha_hasta=hoy, agrupar_por="dia"
        )
        assert len(result) >= 1

    @pytest.mark.asyncio
    async def test_reporte_ventas_cajero(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 1, Decimal("50.00"), Decimal("59.00")
        )

        result = await reportes_service.reporte_ventas(db, agrupar_por="cajero")
        assert len(result) >= 1

    @pytest.mark.asyncio
    async def test_reporte_ventas_filtro_fechas(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 1, Decimal("50.00"), Decimal("59.00")
        )

        futuro = datetime.utcnow().date() + timedelta(days=365)
        result = await reportes_service.reporte_ventas(db, fecha_desde=futuro)
        assert len(result) == 0

    @pytest.mark.asyncio
    async def test_reporte_stock_bajo(self, db):
        base = await _setup_full(db)
        base["producto"].stock_actual = 2
        base["producto"].stock_minimo = 10
        await db.commit()

        result = await reportes_service.reporte_stock_bajo(db)
        assert len(result) >= 1
        assert result[0]["nombre"] == "Torta Choc"
        assert result[0]["deficit"] == -8

    @pytest.mark.asyncio
    async def test_reporte_cuadre_caja(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 2, Decimal("50.00"), Decimal("118.00")
        )

        result = await reportes_service.reporte_cuadre_caja(db)
        assert len(result) >= 1
        r = result[0]
        assert r["total_ingresos"] >= Decimal("118.00")
        assert r["saldo_inicial"] == Decimal("200.00")

    @pytest.mark.asyncio
    async def test_reporte_puntos(self, db):
        base = await _setup_full(db)
        base["cliente"].puntos_actuales = 0
        base["cliente2"].puntos_actuales = 150
        await db.commit()

        result = await reportes_service.reporte_puntos(db)
        assert result["saldo_actual_total"] == 150
        assert result["clientes_con_puntos"] == 1
        assert len(result["top_clientes"]) == 1
        assert result["top_clientes"][0]["puntos_actuales"] == 150


class TestLogsService:
    @pytest.mark.asyncio
    async def test_listar_logs_sin_filtros(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 1, Decimal("50.00"), Decimal("59.00")
        )

        logs, total = await logs_service.listar_logs(db)
        assert total >= 1
        assert len(logs) >= 1

    @pytest.mark.asyncio
    async def test_listar_logs_filtro_modulo(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 1, Decimal("50.00"), Decimal("59.00")
        )

        logs, total = await logs_service.listar_logs(db, modulo="ventas")
        assert total >= 1
        assert all(log.modulo == "ventas" for log in logs)

    @pytest.mark.asyncio
    async def test_listar_logs_filtro_accion(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 1, Decimal("50.00"), Decimal("59.00")
        )

        logs, total = await logs_service.listar_logs(db, accion="CREAR_VENTA")
        assert total >= 1

    @pytest.mark.asyncio
    async def test_listar_logs_filtro_fechas(self, db):
        base = await _setup_full(db)
        await _crear_venta_test(
            db, base, base["producto"], 1, Decimal("50.00"), Decimal("59.00")
        )

        futuro = datetime.utcnow() + timedelta(days=365)
        logs, total = await logs_service.listar_logs(db, fecha_desde=futuro)
        assert total == 0

    @pytest.mark.asyncio
    async def test_listar_logs_paginacion(self, db):
        base = await _setup_full(db)
        for _ in range(3):
            await _crear_venta_test(
                db, base, base["producto"], 1, Decimal("50.00"), Decimal("59.00")
            )

        logs, total = await logs_service.listar_logs(db, pagina=1, limite=2)
        assert len(logs) == 2
        assert total >= 3
