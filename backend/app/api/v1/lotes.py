from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.lotes import LoteCreate, LoteUpdate, LoteResponse
from app.services import lote_service
from app.utils.serials import enum_val

router = APIRouter()


def _to_response(l) -> LoteResponse:
    return LoteResponse(
        id_lote=l.id_lote,
        id_producto=l.id_producto,
        producto=l.producto.nombre,
        fecha_ingreso=l.fecha_ingreso,
        fecha_vencimiento=l.fecha_vencimiento,
        cantidad_inicial=l.cantidad_inicial,
        stock_actual=l.stock_actual,
        estado=enum_val(l.estado),
    )


@router.get("/", response_model=list[LoteResponse])
async def listar_lotes(
    id_producto: int | None = Query(None),
    estado: str | None = Query(None),
    proximos_vencer: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    lotes = await lote_service.listar_lotes(db, id_producto, estado, proximos_vencer)
    return [_to_response(l) for l in lotes]


@router.get("/proximos-vencer", response_model=list[LoteResponse])
async def listar_lotes_proximos_vencer(
    dias: int = Query(7, ge=1),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    lotes = await lote_service.listar_lotes_proximos_vencer(db, dias)
    return [_to_response(l) for l in lotes]


@router.get("/{id}", response_model=LoteResponse)
async def obtener_lote(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    l = await lote_service.obtener_lote(db, id)
    return _to_response(l)


@router.post("/", response_model=LoteResponse, status_code=201)
async def crear_lote(
    data: LoteCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    l = await lote_service.crear_lote(db, data, current_user.id_usuario)
    return _to_response(l)


@router.put("/{id}", response_model=LoteResponse)
async def actualizar_lote(
    id: int,
    data: LoteUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    l = await lote_service.actualizar_lote(db, id, data)
    return _to_response(l)


@router.delete("/{id}", response_model=LoteResponse)
async def eliminar_lote(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    l = await lote_service.soft_delete_lote(db, id, current_user.id_usuario)
    return _to_response(l)
