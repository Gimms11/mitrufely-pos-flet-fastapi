from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.logs import LogResponse, LogListResponse
from app.services import logs_service

router = APIRouter()


def _to_log_response(log) -> LogResponse:
    return LogResponse(
        id_log=log.id_log,
        id_usuario=log.id_usuario,
        usuario=f"{log.usuario.nombres} {log.usuario.apellidos}"
        if log.usuario
        else None,
        modulo=log.modulo,
        accion=log.accion,
        detalle=log.detalle,
        ip_origen=log.ip_origen,
        fecha=log.fecha,
    )


@router.get("/", response_model=LogListResponse)
async def listar_logs(
    id_usuario: int | None = Query(None),
    modulo: str | None = Query(None),
    accion: str | None = Query(None),
    fecha_desde: datetime | None = Query(None),
    fecha_hasta: datetime | None = Query(None),
    pagina: int = Query(1, ge=1),
    limite: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    logs, total = await logs_service.listar_logs(
        db, id_usuario, modulo, accion, fecha_desde, fecha_hasta, pagina, limite
    )
    return LogListResponse(
        items=[_to_log_response(l) for l in logs],
        total=total,
        pagina=pagina,
        limite=limite,
    )
