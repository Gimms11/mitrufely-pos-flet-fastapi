from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.reportes import (
    ReporteVentasItem,
    ReporteStockBajoItem,
    CuadreCajaItem,
    TopClientePuntos,
    ReportePuntosResponse,
)
from app.services import reportes_service

router = APIRouter()


@router.get("/ventas", response_model=list[ReporteVentasItem])
async def reporte_ventas(
    fecha_desde: date | None = Query(None),
    fecha_hasta: date | None = Query(None),
    id_categoria: int | None = Query(None),
    agrupar_por: str = Query("producto"),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    items = await reportes_service.reporte_ventas(
        db, fecha_desde, fecha_hasta, id_categoria, agrupar_por
    )
    return [ReporteVentasItem(**item) for item in items]


@router.get("/stock-bajo", response_model=list[ReporteStockBajoItem])
async def reporte_stock_bajo(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    items = await reportes_service.reporte_stock_bajo(db)
    return [ReporteStockBajoItem(**item) for item in items]


@router.get("/cuadre-caja", response_model=list[CuadreCajaItem])
async def reporte_cuadre_caja(
    fecha_desde: date | None = Query(None),
    fecha_hasta: date | None = Query(None),
    id_usuario: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    items = await reportes_service.reporte_cuadre_caja(
        db, fecha_desde, fecha_hasta, id_usuario
    )
    return [CuadreCajaItem(**item) for item in items]


@router.get("/puntos", response_model=ReportePuntosResponse)
async def reporte_puntos(
    fecha_desde: date | None = Query(None),
    fecha_hasta: date | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    data = await reportes_service.reporte_puntos(db, fecha_desde, fecha_hasta)
    return ReportePuntosResponse(
        puntos_acumulados=data["puntos_acumulados"],
        puntos_canjeados=data["puntos_canjeados"],
        puntos_expirados=data["puntos_expirados"],
        saldo_actual_total=data["saldo_actual_total"],
        clientes_con_puntos=data["clientes_con_puntos"],
        top_clientes=[TopClientePuntos(**tc) for tc in data["top_clientes"]],
    )
