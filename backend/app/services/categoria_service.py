from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.categorias import Categoria
from app.models.productos import Producto
from app.core.exceptions import NotFoundError, BusinessError
from app.schemas.categorias import CategoriaCreate, CategoriaUpdate


async def listar_categorias(db: AsyncSession) -> list[Categoria]:
    result = await db.execute(select(Categoria).where(Categoria.is_deleted == False))
    return list(result.scalars().all())


async def obtener_categoria(db: AsyncSession, id: int) -> Categoria:
    result = await db.execute(select(Categoria).where(Categoria.id_categoria == id))
    categoria = result.scalar_one_or_none()
    if not categoria:
        raise NotFoundError("Categoria", id)
    return categoria


async def crear_categoria(db: AsyncSession, data: CategoriaCreate) -> Categoria:
    existing = await db.execute(
        select(Categoria).where(
            Categoria.nombre == data.nombre,
            Categoria.is_deleted == False,
        )
    )
    if existing.scalar_one_or_none():
        raise BusinessError(f"Ya existe una categoria con el nombre '{data.nombre}'")

    categoria = Categoria(**data.model_dump())
    db.add(categoria)
    await db.commit()
    await db.refresh(categoria)
    return categoria


async def actualizar_categoria(
    db: AsyncSession, id: int, data: CategoriaUpdate
) -> Categoria:
    categoria = await obtener_categoria(db, id)

    update_data = data.model_dump(exclude_unset=True)

    if "nombre" in update_data:
        existing = await db.execute(
            select(Categoria).where(
                Categoria.nombre == update_data["nombre"],
                Categoria.id_categoria != id,
                Categoria.is_deleted == False,
            )
        )
        if existing.scalar_one_or_none():
            raise BusinessError(
                f"Ya existe una categoria con el nombre '{update_data['nombre']}'"
            )

    for field, value in update_data.items():
        setattr(categoria, field, value)

    await db.commit()
    await db.refresh(categoria)
    return categoria


async def eliminar_categoria(db: AsyncSession, id: int) -> None:
    categoria = await obtener_categoria(db, id)

    productos_activos = await db.execute(
        select(Producto).where(
            Producto.id_categoria == id,
            Producto.estado == True,
        )
    )
    if productos_activos.scalars().first():
        raise BusinessError(
            "No se puede eliminar: categoria tiene productos activos asociados"
        )

    categoria.is_deleted = True
    await db.commit()
