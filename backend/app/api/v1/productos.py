from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.productos import (
    ProductoCreate,
    ProductoUpdate,
    ProductoItem,
    ProductoListResponse,
    ProductoStockBajoItem,
)
from app.services import producto_service

router = APIRouter()


def _to_item(p) -> ProductoItem:
    return ProductoItem(
        id_producto=p.id_producto,
        id_categoria=p.id_categoria,
        categoria=p.categoria.nombre,
        nombre=p.nombre,
        descripcion=p.descripcion,
        precio=p.precio,
        stock_actual=p.stock_actual,
        stock_minimo=p.stock_minimo,
        imagen_url=p.imagen_url,
        estado=p.estado,
    )


@router.get("/", response_model=ProductoListResponse)
async def listar_productos(
    pagina: int = Query(1, ge=1),
    limite: int = Query(20, ge=1, le=100),
    id_categoria: int | None = Query(None),
    q: str | None = Query(None),
    incluir_inactivos: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen", "cajero")),
):
    productos, total = await producto_service.listar_productos(
        db, pagina, limite, id_categoria, q, incluir_inactivos
    )
    items = [_to_item(p) for p in productos]
    return ProductoListResponse(items=items, total=total, pagina=pagina, limite=limite)


@router.get("/stock-bajo", response_model=list[ProductoStockBajoItem])
async def listar_stock_bajo(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    productos = await producto_service.listar_stock_bajo(db)
    return [
        ProductoStockBajoItem(
            id_producto=p.id_producto,
            nombre=p.nombre,
            stock_actual=p.stock_actual,
            stock_minimo=p.stock_minimo,
            categoria=p.categoria.nombre,
        )
        for p in productos
    ]


@router.get("/{id}", response_model=ProductoItem)
async def obtener_producto(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    p = await producto_service.obtener_producto(db, id)
    return _to_item(p)


@router.post("/", response_model=ProductoItem, status_code=201)
async def crear_producto(
    data: ProductoCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    p = await producto_service.crear_producto(db, data)
    return _to_item(p)


@router.put("/{id}", response_model=ProductoItem)
async def actualizar_producto(
    id: int,
    data: ProductoUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    p = await producto_service.actualizar_producto(db, id, data)
    return _to_item(p)


@router.delete("/{id}")
async def desactivar_producto(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    await producto_service.desactivar_producto(db, id, current_user.id_usuario)
    return {"detail": "Producto desactivado"}
