from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.models.documentos import Documento
from app.core.exceptions import NotFoundError


async def obtener_documento(db: AsyncSession, id_documento: int) -> Documento:
    result = await db.execute(
        select(Documento)
        .options(selectinload(Documento.venta))
        .where(Documento.id_documento == id_documento)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Documento", id_documento)
    return doc


async def obtener_documento_por_venta(db: AsyncSession, id_venta: int) -> Documento:
    result = await db.execute(
        select(Documento)
        .options(selectinload(Documento.venta))
        .where(Documento.id_venta == id_venta)
    )
    doc = result.scalar_one_or_none()
    if not doc:
        raise NotFoundError("Documento", f"venta {id_venta}")
    return doc
