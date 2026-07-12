from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.promociones import PromocionCreate, PromocionUpdate, PromocionResponse
from app.services import promocion_service

router = APIRouter()


def _to_prom_response(p) -> PromocionResponse:
    return PromocionResponse(
        id_promocion=p.id_promocion,
        nombre=p.nombre,
        porcentaje_descuento=p.porcentaje_descuento,
        costo_puntos=p.costo_puntos,
        fecha_inicio=p.fecha_inicio,
        fecha_fin=p.fecha_fin,
        estado=p.estado,
    )


@router.get("/", response_model=list[PromocionResponse])
async def listar_promociones(
    activas: bool = Query(True),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero", "almacen")),
):
    promociones = await promocion_service.listar_promociones(db, activas)
    return [_to_prom_response(p) for p in promociones]


@router.post("/", response_model=PromocionResponse, status_code=201)
async def crear_promocion(
    data: PromocionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    p = await promocion_service.crear_promocion(db, data)
    return _to_prom_response(p)


@router.put("/{id}", response_model=PromocionResponse)
async def actualizar_promocion(
    id: int,
    data: PromocionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    p = await promocion_service.actualizar_promocion(db, id, data)
    return _to_prom_response(p)


@router.delete("/{id}", response_model=PromocionResponse)
async def desactivar_promocion(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    p = await promocion_service.desactivar_promocion(db, id)
    return _to_prom_response(p)
