from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.puntos import (
    CanjeRequest,
    CanjeResponse,
    MovimientoPuntosResponse,
    ClientePuntosResponse,
)
from app.services import puntos_service
from app.utils.serials import enum_val

router = APIRouter()


def _to_mov_puntos_response(m) -> MovimientoPuntosResponse:
    return MovimientoPuntosResponse(
        id_movimiento_punto=m.id_movimiento_punto,
        tipo_movimiento=enum_val(m.tipo_movimiento),
        cantidad=m.cantidad,
        saldo_puntos_resultante=m.saldo_puntos_resultante,
        id_venta=m.id_venta,
        fecha_movimiento=m.fecha_movimiento,
        fecha_expiracion=m.fecha_expiracion,
        justificacion=m.justificacion,
    )


@router.get("/cliente/{id_cliente}", response_model=ClientePuntosResponse)
async def obtener_puntos_cliente(
    id_cliente: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    data = await puntos_service.obtener_puntos_cliente(db, id_cliente)
    return ClientePuntosResponse(
        id_cliente=data["id_cliente"],
        cliente=data["cliente"],
        puntos_actuales=data["puntos_actuales"],
        movimientos=[_to_mov_puntos_response(m) for m in data["movimientos"]],
    )


@router.post("/canjear", response_model=CanjeResponse)
async def canjear_puntos(
    data: CanjeRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    result = await puntos_service.canjear_puntos(
        db, data.id_cliente, data.puntos_a_usar, current_user.id_usuario
    )
    return CanjeResponse(**result)
