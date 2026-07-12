from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.exceptions import NotFoundError
from app.schemas.categorias import CategoriaCreate, CategoriaUpdate, CategoriaResponse
from app.services import categoria_service

router = APIRouter()


@router.get("/", response_model=list[CategoriaResponse])
async def listar_categorias(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    categorias = await categoria_service.listar_categorias(db)
    return [CategoriaResponse.model_validate(c) for c in categorias]


@router.get("/{id}", response_model=CategoriaResponse)
async def obtener_categoria(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    categoria = await categoria_service.obtener_categoria(db, id)
    if categoria.is_deleted:
        raise NotFoundError("Categoria", id)
    return CategoriaResponse.model_validate(categoria)


@router.post("/", response_model=CategoriaResponse, status_code=201)
async def crear_categoria(
    data: CategoriaCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    categoria = await categoria_service.crear_categoria(db, data)
    return CategoriaResponse.model_validate(categoria)


@router.put("/{id}", response_model=CategoriaResponse)
async def actualizar_categoria(
    id: int,
    data: CategoriaUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    categoria = await categoria_service.actualizar_categoria(db, id, data)
    return CategoriaResponse.model_validate(categoria)


@router.delete("/{id}")
async def eliminar_categoria(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "almacen")),
):
    await categoria_service.eliminar_categoria(db, id)
    return {"detail": "Categoria eliminada"}
