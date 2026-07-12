from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.promociones import Promocion
from app.core.exceptions import NotFoundError
from app.schemas.promociones import PromocionCreate, PromocionUpdate


async def listar_promociones(db: AsyncSession, activas: bool = True) -> list[Promocion]:
    query = select(Promocion)
    if activas:
        query = query.where(Promocion.estado == True)
    result = await db.execute(query)
    return list(result.scalars().all())


async def obtener_promocion(db: AsyncSession, id: int) -> Promocion:
    result = await db.execute(select(Promocion).where(Promocion.id_promocion == id))
    promocion = result.scalar_one_or_none()
    if not promocion:
        raise NotFoundError("Promocion", id)
    return promocion


async def crear_promocion(db: AsyncSession, data: PromocionCreate) -> Promocion:
    promocion = Promocion(**data.model_dump())
    db.add(promocion)
    await db.commit()
    await db.refresh(promocion)
    return promocion


async def actualizar_promocion(
    db: AsyncSession, id: int, data: PromocionUpdate
) -> Promocion:
    promocion = await obtener_promocion(db, id)
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(promocion, field, value)
    await db.commit()
    await db.refresh(promocion)
    return promocion


async def desactivar_promocion(db: AsyncSession, id: int) -> Promocion:
    promocion = await obtener_promocion(db, id)
    promocion.estado = False
    await db.commit()
    await db.refresh(promocion)
    return promocion
