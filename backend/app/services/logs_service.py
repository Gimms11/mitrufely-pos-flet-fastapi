from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.models.logs_sistema import LogSistema


async def listar_logs(
    db: AsyncSession,
    id_usuario: int | None = None,
    modulo: str | None = None,
    accion: str | None = None,
    fecha_desde: datetime | None = None,
    fecha_hasta: datetime | None = None,
    pagina: int = 1,
    limite: int = 50,
) -> tuple[list[LogSistema], int]:
    query = select(LogSistema).options(selectinload(LogSistema.usuario))
    count_query = select(func.count(LogSistema.id_log))

    if id_usuario is not None:
        query = query.where(LogSistema.id_usuario == id_usuario)
        count_query = count_query.where(LogSistema.id_usuario == id_usuario)
    if modulo:
        query = query.where(LogSistema.modulo == modulo)
        count_query = count_query.where(LogSistema.modulo == modulo)
    if accion:
        query = query.where(LogSistema.accion == accion)
        count_query = count_query.where(LogSistema.accion == accion)
    if fecha_desde:
        query = query.where(LogSistema.fecha >= fecha_desde)
        count_query = count_query.where(LogSistema.fecha >= fecha_desde)
    if fecha_hasta:
        query = query.where(LogSistema.fecha <= fecha_hasta)
        count_query = count_query.where(LogSistema.fecha <= fecha_hasta)

    result_total = await db.execute(count_query)
    total = result_total.scalar()

    query = (
        query.order_by(LogSistema.fecha.desc())
        .offset((pagina - 1) * limite)
        .limit(limite)
    )
    result = await db.execute(query)
    return list(result.scalars().all()), total
