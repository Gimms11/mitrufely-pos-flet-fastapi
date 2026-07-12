import unicodedata
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, func
from sqlalchemy.orm import selectinload
from app.models.productos import Producto
from app.models.lotes import Lote
from app.models.categorias import Categoria
from app.models.enums import TipoMovimientoKardex
from app.core.exceptions import NotFoundError, BusinessError
from app.schemas.productos import ProductoCreate, ProductoUpdate
from app.services import kardex_service


def _sin_tildes(s: str) -> str:
    if not s:
        return ""
    nf = unicodedata.normalize("NFD", s)
    return "".join(c for c in nf if unicodedata.category(c) != "Mn")


async def listar_productos(
    db: AsyncSession,
    pagina: int = 1,
    limite: int = 20,
    id_categoria: int | None = None,
    q: str | None = None,
    incluir_inactivos: bool = False,
) -> tuple[list[Producto], int]:
    query = select(Producto).options(selectinload(Producto.categoria))
    count_query = select(Producto)

    if id_categoria is not None:
        query = query.where(Producto.id_categoria == id_categoria)
        count_query = count_query.where(Producto.id_categoria == id_categoria)

    if q:
        # Busqueda tolerante a tildes (translate quita acentos en SQL).
        acentos = "áéíóúÁÉÍÓÚñÑ"
        sin_acentos = "aeiouAEIOUnN"
        col_nombre = func.translate(
            func.coalesce(Producto.nombre, ""), acentos, sin_acentos
        )
        col_desc = func.translate(
            func.coalesce(Producto.descripcion, ""), acentos, sin_acentos
        )
        patron = f"%{_sin_tildes(q)}%"
        filtro = or_(
            col_nombre.ilike(patron),
            col_desc.ilike(patron),
        )
        query = query.where(filtro)
        count_query = count_query.where(filtro)

    if not incluir_inactivos:
        query = query.where(Producto.estado == True)
        count_query = count_query.where(Producto.estado == True)

    result_count = await db.execute(count_query)
    total = len(result_count.scalars().all())

    query = query.offset((pagina - 1) * limite).limit(limite)
    result = await db.execute(query)
    return list(result.scalars().all()), total


async def obtener_producto(db: AsyncSession, id: int) -> Producto:
    result = await db.execute(
        select(Producto)
        .options(selectinload(Producto.categoria))
        .where(Producto.id_producto == id)
    )
    producto = result.scalar_one_or_none()
    if not producto:
        raise NotFoundError("Producto", id)
    return producto


async def obtener_producto_con_lock(db: AsyncSession, id: int) -> Producto:
    result = await db.execute(
        select(Producto)
        .options(selectinload(Producto.categoria))
        .where(Producto.id_producto == id)
        .with_for_update()
    )
    producto = result.scalar_one_or_none()
    if not producto:
        raise NotFoundError("Producto", id)
    return producto


async def crear_producto(db: AsyncSession, data: ProductoCreate) -> Producto:
    categoria = await db.execute(
        select(Categoria).where(
            Categoria.id_categoria == data.id_categoria,
            Categoria.is_deleted == False,
        )
    )
    if not categoria.scalar_one_or_none():
        raise BusinessError("Categoria no existe o fue eliminada")

    producto = Producto(**data.model_dump())
    db.add(producto)
    await db.commit()
    await db.refresh(producto)
    return await obtener_producto(db, producto.id_producto)


async def actualizar_producto(
    db: AsyncSession, id: int, data: ProductoUpdate
) -> Producto:
    producto = await obtener_producto(db, id)

    update_data = data.model_dump(exclude_unset=True)

    if "id_categoria" in update_data:
        categoria = await db.execute(
            select(Categoria).where(
                Categoria.id_categoria == update_data["id_categoria"],
                Categoria.is_deleted == False,
            )
        )
        if not categoria.scalar_one_or_none():
            raise BusinessError("Categoria no existe o fue eliminada")

    for field, value in update_data.items():
        setattr(producto, field, value)

    await db.commit()
    await db.refresh(producto)
    return await obtener_producto(db, producto.id_producto)


async def desactivar_producto(db: AsyncSession, id: int, id_usuario: int) -> None:
    producto = await obtener_producto_con_lock(db, id)

    lotes_result = await db.execute(
        select(Lote).where(
            Lote.id_producto == id,
            Lote.is_deleted == False,
        )
    )
    lotes = lotes_result.scalars().all()

    producto.estado = False

    for lote in lotes:
        if lote.stock_actual > 0:
            await kardex_service.registrar_movimiento(
                db,
                id_producto=id,
                id_lote=lote.id_lote,
                id_usuario=id_usuario,
                tipo_movimiento=TipoMovimientoKardex.MERMA,
                cantidad=-lote.stock_actual,
                justificacion=f"Desactivacion de producto #{id}",
            )
        lote.is_deleted = True
        lote.stock_actual = 0

    producto.stock_actual = 0
    await db.commit()


async def listar_stock_bajo(db: AsyncSession) -> list[Producto]:
    result = await db.execute(
        select(Producto)
        .options(selectinload(Producto.categoria))
        .where(
            Producto.estado == True,
            Producto.stock_actual <= Producto.stock_minimo,
            Producto.stock_minimo != None,
        )
    )
    return list(result.scalars().all())
