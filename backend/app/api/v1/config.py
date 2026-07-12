from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.recompensas import ConfigRecompensasUpdate, ConfigRecompensasResponse
from app.services import puntos_service

router = APIRouter()


def _to_config_response(c) -> ConfigRecompensasResponse:
    return ConfigRecompensasResponse(
        id_config=c.id_config,
        tasa_conversion=c.tasa_conversion,
        limite_puntos_billetera=c.limite_puntos_billetera,
        dias_expiracion=c.dias_expiracion,
        estado=c.estado,
    )


@router.get("/recompensas", response_model=ConfigRecompensasResponse)
async def obtener_config_recompensas(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    c = await puntos_service.obtener_config_recompensas(db)
    return _to_config_response(c)


@router.put("/recompensas", response_model=ConfigRecompensasResponse)
async def actualizar_config_recompensas(
    data: ConfigRecompensasUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    ip_origen = request.client.host if request.client else None
    c = await puntos_service.actualizar_config_recompensas(
        db,
        data.tasa_conversion,
        data.limite_puntos_billetera,
        data.dias_expiracion,
        current_user.id_usuario,
        ip_origen,
    )
    return _to_config_response(c)
