import asyncio
from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_async_session
from app.core.security import hash_password
from app.models.roles import Rol
from app.models.usuarios import Usuario
from app.models.cajas import Caja
from app.models.configuracion_recompensas import ConfiguracionRecompensas
from app.models.clientes import Cliente
from app.models.categorias import Categoria
from app.models.productos import Producto
from app.models.lotes import Lote
from app.models.enums import EstadoLote


async def seed():
    async with get_async_session()() as db:
        # 1. Crear o recuperar roles
        roles = {}
        for role_name in ["admin", "cajero", "almacen"]:
            result = await db.execute(select(Rol).where(Rol.nombre == role_name))
            rol = result.scalars().first()
            if not rol:
                rol = Rol(nombre=role_name)
                db.add(rol)
                await db.flush()  # Para obtener el id_rol autogenerado
            roles[role_name] = rol

        # 2. Crear administrador si no existe
        result = await db.execute(
            select(Usuario).where(Usuario.email == "admin@mitrufely.pe")
        )
        admin_user = result.scalars().first()
        if not admin_user:
            db.add(
                Usuario(
                    id_rol=roles["admin"].id_rol,
                    nombres="Admin",
                    apellidos="Sistema",
                    email="admin@mitrufely.pe",
                    password_hash=hash_password("admin123"),
                    estado=True,
                )
            )

        # 3. Crear caja si no existe
        result = await db.execute(select(Caja).where(Caja.nombre == "Caja Principal"))
        caja = result.scalars().first()
        if not caja:
            db.add(Caja(nombre="Caja Principal", estado=True))

        # 4. Crear configuración de recompensas si no existe
        result = await db.execute(select(ConfiguracionRecompensas))
        config = result.scalars().first()
        if not config:
            db.add(
                ConfiguracionRecompensas(
                    tasa_conversion=0.05,
                    limite_puntos_billetera=10000,
                    dias_expiracion=365,
                    estado=True,
                )
            )

        # 5. Crear cliente Público General si no existe
        # IMPORTANTE: el nombre completo ("Público General") debe poder ser
        # buscado por el frontend, asi que lo ponemos junto en `nombres`.
        result = await db.execute(
            select(Cliente).where(Cliente.numero_documento == "00000000")
        )
        publico_general = result.scalars().first()
        if not publico_general:
            db.add(
                Cliente(
                    tipo_documento="DNI",
                    numero_documento="00000000",
                    nombres="Público General",
                    apellido_paterno="Consumidor",
                    apellido_materno="Final",
                )
            )

        # 6. Crear categorías base si no existen
        categorias_seed = ["Galletas", "Bebidas", "Lácteos", "Snacks", "Panadería"]
        cat_map = {}
        for cat_nombre in categorias_seed:
            result = await db.execute(
                select(Categoria).where(Categoria.nombre == cat_nombre)
            )
            cat = result.scalars().first()
            if not cat:
                cat = Categoria(nombre=cat_nombre)
                db.add(cat)
                await db.flush()
            cat_map[cat_nombre] = cat

        # 7. Crear productos de catálogo si no hay ninguno
        result = await db.execute(select(Producto))
        productos_existentes = result.scalars().first()
        if not productos_existentes:
            productos_seed = [
                ("Galleta Oreo x6", "Galletas", 5.25, 100),
                ("Coca Cola 1.5L", "Bebidas", 7.50, 80),
                ("Leche Gloria 1L", "Lácteos", 4.80, 60),
                ("Papitas Lay's", "Snacks", 6.00, 50),
                ("Pan Francés (kg)", "Panadería", 5.00, 40),
                ("Galleta Soda x6", "Galletas", 4.50, 90),
                ("Inka Kola 1.5L", "Bebidas", 7.50, 70),
                ("Yogurt Gloria", "Lácteos", 3.50, 55),
                ("Cheetos", "Snacks", 5.50, 45),
                ("Pan Dulce", "Panadería", 2.50, 100),
            ]
            for nombre, cat_nombre, precio, stock_min in productos_seed:
                db.add(
                    Producto(
                        id_categoria=cat_map[cat_nombre].id_categoria,
                        nombre=nombre,
                        precio=precio,
                        stock_actual=0,  # se llena al crear lotes
                        stock_minimo=stock_min,
                        estado=True,
                    )
                )
            await db.flush()

        # 8. Crear un lote con vencimiento futuro para cada producto sin lotes
        #    (FEFO exige lotes no vencidos para poder vender).
        result = await db.execute(select(Producto))
        todos_productos = result.scalars().all()
        venc_futuro = datetime.utcnow() + timedelta(days=180)
        for prod in todos_productos:
            # Verificar si ya tiene algun lote
            r2 = await db.execute(select(Lote).where(Lote.id_producto == prod.id_producto))
            lotes_prod = r2.scalars().first()
            if not lotes_prod:
                cantidad = 100
                db.add(
                    Lote(
                        id_producto=prod.id_producto,
                        fecha_ingreso=datetime.utcnow(),
                        fecha_vencimiento=venc_futuro,
                        cantidad_inicial=cantidad,
                        stock_actual=cantidad,
                        estado=EstadoLote.ACTIVO,
                        is_deleted=False,
                    )
                )
                # Actualizar stock agregado del producto
                prod.stock_actual = (prod.stock_actual or 0) + cantidad

        await db.commit()
        print(
            "Seed completado: roles, admin, caja, config recompensas, "
            "cliente Publico General, categorias, productos y lotes iniciales"
        )


if __name__ == "__main__":
    asyncio.run(seed())
