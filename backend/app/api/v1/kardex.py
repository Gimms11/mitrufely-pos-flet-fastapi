from fastapi import APIRouter, Depends, Query
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.kardex import KardexResponse
from app.services import kardex_service

router = APIRouter()


def _to_response(m) -> KardexResponse:
    return KardexResponse(
        id_movimiento=m.id_movimiento,
        id_producto=m.id_producto,
        producto=m.producto.nombre,
        id_lote=m.id_lote,
        id_detalle=m.id_detalle,
        id_usuario=m.id_usuario,
        usuario=f"{m.usuario.nombres} {m.usuario.apellidos}",
        tipo_movimiento=m.tipo_movimiento.value,
        cantidad=m.cantidad,
        justificacion=m.justificacion,
        fecha_movimiento=m.fecha_movimiento,
    )


@router.get("/", response_model=list[KardexResponse])
async def listar_movimientos(
    id_producto: int | None = Query(None),
    tipo: str | None = Query(None),
    fecha_desde: datetime | None = Query(None),
    fecha_hasta: datetime | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    movimientos = await kardex_service.listar_movimientos(
        db, id_producto, tipo, fecha_desde, fecha_hasta
    )
    return [_to_response(m) for m in movimientos]


@router.get("/producto/{id}", response_model=list[KardexResponse])
async def listar_movimientos_producto(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    movimientos = await kardex_service.listar_movimientos_producto(db, id)
    return [_to_response(m) for m in movimientos]
