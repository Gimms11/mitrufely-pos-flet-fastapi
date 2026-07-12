from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.documentos import Documento


def enum_val(v):
    """Serializa un campo que puede ser un Enum de SQLAlchemy/Python o un str.

    SQLAlchemy a veces devuelve los campos enum ya como string (según el dialecto
    y el tipo de columna), lo que rompia el patron `x.value if x else None`
    con AttributeError: 'str' object has no attribute 'value'.

    Uso:  estado=enum_val(t.estado)   en vez de   t.estado.value if t.estado else None
    """
    if v is None:
        return None
    return v.value if hasattr(v, "value") else v


async def generar_correlativo(db: AsyncSession, serie: str) -> str:
    result = await db.execute(
        select(func.max(Documento.numero_correlativo)).where(
            Documento.numero_serie == serie
        )
    )
    max_corr = result.scalar()
    if max_corr is None:
        return "00000001"
    next_num = int(max_corr) + 1
    return str(next_num).zfill(8)
