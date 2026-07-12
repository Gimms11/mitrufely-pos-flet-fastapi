import pytest
from sqlalchemy import select, func
from app.models.roles import Rol
from app.models.usuarios import Usuario
from app.models.clientes import Cliente
from app.models.categorias import Categoria
from app.models.productos import Producto
from app.models.lotes import Lote
from app.models.cajas import Caja
from app.models.configuracion_recompensas import ConfiguracionRecompensas
from app.models.enums import (
    EstadoLote,
    EstadoTurno,
    TipoMovimientoCaja,
    TipoDocumentoCliente,
    Sexo,
)
from app.core.security import hash_password
from app.services import (
    usuario_service,
    cliente_service,
    categoria_service,
    producto_service,
    lote_service,
    caja_service,
    puntos_service,
    promocion_service,
)
from app.core.exceptions import NotFoundError, BusinessError
from decimal import Decimal
from datetime import datetime, timedelta


async def _create_test_roles(db):
    roles = {}
    for name in ["admin", "cajero", "almacen"]:
        result = await db.execute(select(Rol).where(Rol.nombre == name))
        rol = result.scalar_one_or_none()
        if not rol:
            rol = Rol(nombre=name)
            db.add(rol)
            await db.flush()
        roles[name] = rol
    return roles


async def _create_test_user(db, roles, name="admin"):
    result = await db.execute(
        select(Usuario).where(Usuario.email == f"{name}@test.com")
    )
    user = result.scalar_one_or_none()
    if not user:
        user = Usuario(
            id_rol=roles[name].id_rol,
            nombres=name.capitalize(),
            apellidos="Test",
            email=f"{name}@test.com",
            password_hash=hash_password("test123"),
            estado=True,
        )
        db.add(user)
        await db.flush()
    return user


async def _create_test_categoria(db):
    result = await db.execute(
        select(Categoria).where(Categoria.nombre == "Test Categoria")
    )
    cat = result.scalar_one_or_none()
    if not cat:
        cat = Categoria(nombre="Test Categoria", descripcion="Test description")
        db.add(cat)
        await db.flush()
    return cat


async def _create_test_producto(db, categoria):
    result = await db.execute(select(Producto).where(Producto.nombre == "Test Product"))
    prod = result.scalar_one_or_none()
    if not prod:
        prod = Producto(
            id_categoria=categoria.id_categoria,
            nombre="Test Product",
            precio=Decimal("50.00"),
            stock_actual=100,
            stock_minimo=5,
            estado=True,
        )
        db.add(prod)
        await db.flush()
    return prod


class TestUsuarioService:
    @pytest.mark.asyncio
    async def test_listar_usuarios(self, db):
        roles = await _create_test_roles(db)
        user = await _create_test_user(db, roles, "cajero")
        await db.commit()

        usuarios = await usuario_service.listar_usuarios(db)
        assert len(usuarios) >= 1

    @pytest.mark.asyncio
    async def test_crear_usuario(self, db):
        roles = await _create_test_roles(db)
        from app.schemas.usuarios import UsuarioCreate

        data = UsuarioCreate(
            id_rol=roles["cajero"].id_rol,
            nombres="Nuevo",
            apellidos="Usuario",
            email="nuevo@test.com",
            password="pass123",
            estado=True,
        )
        user = await usuario_service.crear_usuario(db, data)
        assert user.email == "nuevo@test.com"
        assert user.rol.nombre == "cajero"

    @pytest.mark.asyncio
    async def test_desactivar_usuario(self, db):
        roles = await _create_test_roles(db)
        user = await _create_test_user(db, roles, "cajero")
        await db.commit()

        await usuario_service.desactivar_usuario(db, user.id_usuario)
        updated = await usuario_service.obtener_usuario(db, user.id_usuario)
        assert updated.estado is False

    @pytest.mark.asyncio
    async def test_email_duplicado(self, db):
        roles = await _create_test_roles(db)
        await _create_test_user(db, roles, "cajero")
        await db.commit()

        from app.schemas.usuarios import UsuarioCreate

        data = UsuarioCreate(
            id_rol=roles["cajero"].id_rol,
            nombres="Otro",
            apellidos="Usuario",
            email="cajero@test.com",
            password="pass123",
            estado=True,
        )
        with pytest.raises(BusinessError, match="Email ya registrado"):
            await usuario_service.crear_usuario(db, data)

    @pytest.mark.asyncio
    async def test_obtener_no_encontrado(self, db):
        with pytest.raises(NotFoundError):
            await usuario_service.obtener_usuario(db, 99999)


class TestClienteService:
    @pytest.mark.asyncio
    async def test_crear_cliente(self, db):
        from app.schemas.clientes import ClienteCreate

        data = ClienteCreate(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="12345678",
            nombres="Juan",
            apellido_paterno="Perez",
            apellido_materno="Garcia",
            email="juan@test.com",
        )
        cliente = await cliente_service.crear_cliente(db, data)
        assert cliente.numero_documento == "12345678"
        assert cliente.nombres == "Juan"

    @pytest.mark.asyncio
    async def test_buscar_por_documento(self, db):
        from app.schemas.clientes import ClienteCreate

        data = ClienteCreate(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="87654321",
            nombres="Maria",
            apellido_paterno="Lopez",
            apellido_materno="Diaz",
        )
        await cliente_service.crear_cliente(db, data)

        cliente = await cliente_service.buscar_cliente_por_documento(db, "87654321")
        assert cliente.nombres == "Maria"

    @pytest.mark.asyncio
    async def test_soft_delete_cliente(self, db):
        from app.schemas.clientes import ClienteCreate

        data = ClienteCreate(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="11111111",
            nombres="Delete",
            apellido_paterno="Me",
            apellido_materno="Please",
        )
        cliente = await cliente_service.crear_cliente(db, data)
        await cliente_service.soft_delete_cliente(db, cliente.id_cliente)

        with pytest.raises(NotFoundError):
            await cliente_service.buscar_cliente_por_documento(db, "11111111")

    @pytest.mark.asyncio
    async def test_documento_duplicado(self, db):
        from app.schemas.clientes import ClienteCreate

        data = ClienteCreate(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="22222222",
            nombres="First",
            apellido_paterno="User",
            apellido_materno="A",
        )
        await cliente_service.crear_cliente(db, data)

        data2 = ClienteCreate(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="22222222",
            nombres="Second",
            apellido_paterno="User",
            apellido_materno="B",
        )
        with pytest.raises(BusinessError):
            await cliente_service.crear_cliente(db, data2)


class TestCategoriaService:
    @pytest.mark.asyncio
    async def test_crear_categoria(self, db):
        from app.schemas.categorias import CategoriaCreate

        data = CategoriaCreate(nombre="Bebidas", descripcion="Todo tipo de bebidas")
        cat = await categoria_service.crear_categoria(db, data)
        assert cat.nombre == "Bebidas"

    @pytest.mark.asyncio
    async def test_nombre_duplicado(self, db):
        from app.schemas.categorias import CategoriaCreate

        data = CategoriaCreate(nombre="Unica")
        await categoria_service.crear_categoria(db, data)
        with pytest.raises(BusinessError):
            await categoria_service.crear_categoria(db, CategoriaCreate(nombre="Unica"))

    @pytest.mark.asyncio
    async def test_eliminar_categoria_con_productos(self, db):
        from app.schemas.categorias import CategoriaCreate

        cat_data = CategoriaCreate(nombre="Con Productos")
        cat = await categoria_service.crear_categoria(db, cat_data)

        prod = Producto(
            id_categoria=cat.id_categoria,
            nombre="Prod",
            precio=Decimal("10.00"),
            stock_actual=10,
            estado=True,
        )
        db.add(prod)
        await db.commit()

        with pytest.raises(BusinessError):
            await categoria_service.eliminar_categoria(db, cat.id_categoria)

    @pytest.mark.asyncio
    async def test_eliminar_categoria_vacia(self, db):
        from app.schemas.categorias import CategoriaCreate

        data = CategoriaCreate(nombre="Vacia")
        cat = await categoria_service.crear_categoria(db, data)

        await categoria_service.eliminar_categoria(db, cat.id_categoria)
        deleted = await db.execute(
            select(Categoria).where(Categoria.id_categoria == cat.id_categoria)
        )
        assert deleted.scalar_one_or_none().is_deleted is True


class TestProductoService:
    @pytest.mark.asyncio
    async def test_crear_producto(self, db):
        from app.schemas.productos import ProductoCreate

        cat = await _create_test_categoria(db)
        await db.commit()

        data = ProductoCreate(
            id_categoria=cat.id_categoria,
            nombre="Producto Nuevo",
            precio=Decimal("25.50"),
            stock_minimo=10,
            estado=True,
        )
        prod = await producto_service.crear_producto(db, data)
        assert prod.nombre == "Producto Nuevo"
        assert prod.precio == Decimal("25.50")

    @pytest.mark.asyncio
    async def test_stock_bajo(self, db):
        cat = await _create_test_categoria(db)
        prod = Producto(
            id_categoria=cat.id_categoria,
            nombre="Low Stock",
            precio=Decimal("5.00"),
            stock_actual=2,
            stock_minimo=10,
            estado=True,
        )
        db.add(prod)
        await db.commit()

        bajos = await producto_service.listar_stock_bajo(db)
        assert len(bajos) >= 1
        assert any(p.nombre == "Low Stock" for p in bajos)

    @pytest.mark.asyncio
    async def test_desactivar_producto(self, db):
        cat = await _create_test_categoria(db)
        prod = Producto(
            id_categoria=cat.id_categoria,
            nombre="To Deactivate",
            precio=Decimal("15.00"),
            stock_actual=50,
            stock_minimo=5,
            estado=True,
        )
        db.add(prod)
        await db.flush()
        lote = Lote(
            id_producto=prod.id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=30),
            cantidad_inicial=50,
            stock_actual=50,
            estado=EstadoLote.ACTIVO,
        )
        db.add(lote)
        await db.flush()
        await db.commit()

        await producto_service.desactivar_producto(db, prod.id_producto, 1)
        updated = await producto_service.obtener_producto(db, prod.id_producto)
        assert updated.estado is False
        assert updated.stock_actual == 0


class TestLoteService:
    @pytest.mark.asyncio
    async def test_crear_lote(self, db):
        from app.schemas.lotes import LoteCreate

        cat = await _create_test_categoria(db)
        prod = Producto(
            id_categoria=cat.id_categoria,
            nombre="Producto Lote",
            precio=Decimal("30.00"),
            stock_actual=0,
            stock_minimo=5,
            estado=True,
        )
        db.add(prod)
        await db.flush()
        await db.commit()

        data = LoteCreate(
            id_producto=prod.id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=60),
            cantidad_inicial=100,
        )
        lote = await lote_service.crear_lote(db, data, 1)
        assert lote.cantidad_inicial == 100
        assert lote.stock_actual == 100
        assert lote.estado == EstadoLote.ACTIVO

        updated_prod = await producto_service.obtener_producto(db, prod.id_producto)
        assert updated_prod.stock_actual == 100

    @pytest.mark.asyncio
    async def test_soft_delete_lote(self, db):
        from app.schemas.lotes import LoteCreate

        cat = await _create_test_categoria(db)
        prod = Producto(
            id_categoria=cat.id_categoria,
            nombre="Prod Lote Delete",
            precio=Decimal("20.00"),
            stock_actual=50,
            stock_minimo=5,
            estado=True,
        )
        db.add(prod)
        await db.flush()
        lote = Lote(
            id_producto=prod.id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=30),
            cantidad_inicial=50,
            stock_actual=50,
            estado=EstadoLote.ACTIVO,
        )
        db.add(lote)
        await db.flush()
        await db.commit()

        deleted = await lote_service.soft_delete_lote(db, lote.id_lote, 1)
        assert deleted.is_deleted is True
        assert deleted.stock_actual == 0

        updated_prod = await producto_service.obtener_producto(db, prod.id_producto)
        assert updated_prod.stock_actual == 0

    @pytest.mark.asyncio
    async def test_lotes_proximos_vencer(self, db):
        cat = await _create_test_categoria(db)
        prod = Producto(
            id_categoria=cat.id_categoria,
            nombre="Prod Proximo Vencer",
            precio=Decimal("10.00"),
            stock_actual=30,
            stock_minimo=5,
            estado=True,
        )
        db.add(prod)
        await db.flush()
        lote = Lote(
            id_producto=prod.id_producto,
            fecha_vencimiento=datetime.utcnow() + timedelta(days=3),
            cantidad_inicial=30,
            stock_actual=30,
            estado=EstadoLote.ACTIVO,
        )
        db.add(lote)
        await db.flush()
        await db.commit()

        proximos = await lote_service.listar_lotes_proximos_vencer(db, dias=7)
        assert len(proximos) >= 1


class TestCajaService:
    @pytest.mark.asyncio
    async def setup_caja(self, db):
        result = await db.execute(select(Caja).where(Caja.nombre == "Caja Principal"))
        caja = result.scalar_one_or_none()
        if not caja:
            caja = Caja(nombre="Caja Principal", estado=True)
            db.add(caja)
            await db.flush()
        return caja

    @pytest.mark.asyncio
    async def test_abrir_turno(self, db):
        from app.schemas.caja import TurnoAbrirRequest

        caja = await self.setup_caja(db)
        roles = await _create_test_roles(db)
        user = await _create_test_user(db, roles, "cajero")
        await db.commit()

        data = TurnoAbrirRequest(id_caja=caja.id_caja, saldo_inicial=Decimal("200.00"))
        turno = await caja_service.abrir_turno(db, data, user.id_usuario)
        assert turno.estado == EstadoTurno.ABIERTO
        assert turno.saldo_inicial == Decimal("200.00")

        turno_actual = await caja_service.obtener_turno_actual(db, user.id_usuario)
        assert turno_actual is not None
        assert turno_actual.id_turno == turno.id_turno

    @pytest.mark.asyncio
    async def test_no_doble_apertura(self, db):
        from app.schemas.caja import TurnoAbrirRequest

        caja = await self.setup_caja(db)
        roles = await _create_test_roles(db)
        user = await _create_test_user(db, roles, "cajero")
        await db.commit()

        data = TurnoAbrirRequest(id_caja=caja.id_caja, saldo_inicial=Decimal("100.00"))
        await caja_service.abrir_turno(db, data, user.id_usuario)

        with pytest.raises(BusinessError, match="Ya tienes un turno abierto"):
            await caja_service.abrir_turno(db, data, user.id_usuario)

    @pytest.mark.asyncio
    async def test_cerrar_turno(self, db):
        from app.schemas.caja import TurnoAbrirRequest, TurnoCerrarRequest

        caja = await self.setup_caja(db)
        roles = await _create_test_roles(db)
        user = await _create_test_user(db, roles, "cajero")
        await db.commit()

        data = TurnoAbrirRequest(id_caja=caja.id_caja, saldo_inicial=Decimal("200.00"))
        await caja_service.abrir_turno(db, data, user.id_usuario)

        cierre = TurnoCerrarRequest(saldo_final_real=Decimal("200.00"))
        turno = await caja_service.cerrar_turno(db, cierre, user.id_usuario)
        assert turno.estado == EstadoTurno.CERRADO
        assert turno.saldo_final_real == Decimal("200.00")

    @pytest.mark.asyncio
    async def test_registrar_movimiento_manual(self, db):
        from app.schemas.caja import TurnoAbrirRequest

        caja = await self.setup_caja(db)
        roles = await _create_test_roles(db)
        user = await _create_test_user(db, roles, "cajero")
        await db.commit()

        data = TurnoAbrirRequest(id_caja=caja.id_caja, saldo_inicial=Decimal("500.00"))
        await caja_service.abrir_turno(db, data, user.id_usuario)

        mov = await caja_service.registrar_movimiento_manual(
            db,
            user.id_usuario,
            TipoMovimientoCaja.EGRESO.value,
            Decimal("50.00"),
            "Compra de materiales",
        )
        assert mov.monto == Decimal("50.00")
        assert mov.tipo == TipoMovimientoCaja.EGRESO

    @pytest.mark.asyncio
    async def test_egreso_supera_saldo(self, db):
        from app.schemas.caja import TurnoAbrirRequest

        caja = await self.setup_caja(db)
        roles = await _create_test_roles(db)
        user = await _create_test_user(db, roles, "cajero")
        await db.commit()

        data = TurnoAbrirRequest(id_caja=caja.id_caja, saldo_inicial=Decimal("100.00"))
        await caja_service.abrir_turno(db, data, user.id_usuario)

        with pytest.raises(BusinessError, match="supera el saldo disponible"):
            await caja_service.registrar_movimiento_manual(
                db,
                user.id_usuario,
                TipoMovimientoCaja.EGRESO.value,
                Decimal("500.00"),
                "Demasiado",
            )


class TestPuntosService:
    @pytest.mark.asyncio
    async def setup_config(self, db):
        result = await db.execute(
            select(ConfiguracionRecompensas).where(
                ConfiguracionRecompensas.estado == True
            )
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
        return config

    @pytest.mark.asyncio
    async def test_obtener_puntos_cliente(self, db):
        from app.schemas.clientes import ClienteCreate

        await self.setup_config(db)
        data = ClienteCreate(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="33333333",
            nombres="Puntos",
            apellido_paterno="Cliente",
            apellido_materno="Test",
        )
        cliente = await cliente_service.crear_cliente(db, data)
        cliente.puntos_actuales = 500
        await db.commit()

        result = await puntos_service.obtener_puntos_cliente(db, cliente.id_cliente)
        assert result["puntos_actuales"] == 500

    @pytest.mark.asyncio
    async def test_canjear_puntos(self, db):
        from app.schemas.clientes import ClienteCreate

        await self.setup_config(db)
        data = ClienteCreate(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="44444444",
            nombres="Canje",
            apellido_paterno="Cliente",
            apellido_materno="Test",
        )
        cliente = await cliente_service.crear_cliente(db, data)
        cliente.puntos_actuales = 1000
        await db.commit()

        result = await puntos_service.canjear_puntos(db, cliente.id_cliente, 100, 1)
        assert result["puntos_usados"] == 100
        assert result["puntos_restantes"] == 900

        updated = await puntos_service.obtener_puntos_cliente(db, cliente.id_cliente)
        assert updated["puntos_actuales"] == 900

    @pytest.mark.asyncio
    async def test_canjear_puntos_insuficientes(self, db):
        from app.schemas.clientes import ClienteCreate

        await self.setup_config(db)
        data = ClienteCreate(
            tipo_documento=TipoDocumentoCliente.DNI,
            numero_documento="55555555",
            nombres="Sin",
            apellido_paterno="Puntos",
            apellido_materno="Suficientes",
        )
        cliente = await cliente_service.crear_cliente(db, data)
        cliente.puntos_actuales = 50
        await db.commit()

        with pytest.raises(BusinessError, match="Puntos insuficientes"):
            await puntos_service.canjear_puntos(db, cliente.id_cliente, 500, 1)


class TestPromocionService:
    @pytest.mark.asyncio
    async def test_crear_promocion(self, db):
        from app.schemas.promociones import PromocionCreate

        data = PromocionCreate(
            nombre="Descuento Verano",
            porcentaje_descuento=Decimal("15.00"),
            costo_puntos=200,
            fecha_inicio=datetime.utcnow(),
            fecha_fin=datetime.utcnow() + timedelta(days=30),
        )
        promo = await promocion_service.crear_promocion(db, data)
        assert promo.nombre == "Descuento Verano"
        assert promo.porcentaje_descuento == Decimal("15.00")

    @pytest.mark.asyncio
    async def test_desactivar_promocion(self, db):
        from app.schemas.promociones import PromocionCreate

        data = PromocionCreate(
            nombre="Promo Temporal",
            porcentaje_descuento=Decimal("10.00"),
            costo_puntos=100,
            fecha_inicio=datetime.utcnow(),
            fecha_fin=datetime.utcnow() + timedelta(days=15),
        )
        promo = await promocion_service.crear_promocion(db, data)

        desactivada = await promocion_service.desactivar_promocion(
            db, promo.id_promocion
        )
        assert desactivada.estado is False

    @pytest.mark.asyncio
    async def test_listar_activas(self, db):
        from app.schemas.promociones import PromocionCreate

        data1 = PromocionCreate(
            nombre="Activa",
            porcentaje_descuento=Decimal("5.00"),
            costo_puntos=50,
            fecha_inicio=datetime.utcnow(),
            fecha_fin=datetime.utcnow() + timedelta(days=30),
        )
        p1 = await promocion_service.crear_promocion(db, data1)

        data2 = PromocionCreate(
            nombre="Inactiva",
            porcentaje_descuento=Decimal("20.00"),
            costo_puntos=500,
            fecha_inicio=datetime.utcnow(),
            fecha_fin=datetime.utcnow() + timedelta(days=30),
        )
        p2 = await promocion_service.crear_promocion(db, data2)
        await promocion_service.desactivar_promocion(db, p2.id_promocion)

        activas = await promocion_service.listar_promociones(db, activas=True)
        assert any(p.nombre == "Activa" for p in activas)
        assert not any(p.nombre == "Inactiva" for p in activas)
