from decimal import Decimal
from typing import Optional
from pydantic import BaseModel


class ProductoCreate(BaseModel):
    id_categoria: int
    nombre: str
    descripcion: Optional[str] = None
    precio: Decimal
    stock_minimo: Optional[int] = None
    imagen_url: Optional[str] = None
    estado: bool = True


class ProductoUpdate(BaseModel):
    id_categoria: Optional[int] = None
    nombre: Optional[str] = None
    descripcion: Optional[str] = None
    precio: Optional[Decimal] = None
    stock_minimo: Optional[int] = None
    imagen_url: Optional[str] = None
    estado: Optional[bool] = None


class ProductoItem(BaseModel):
    id_producto: int
    id_categoria: int
    categoria: Optional[str] = None
    nombre: str
    descripcion: Optional[str] = None
    precio: Decimal
    stock_actual: int
    stock_minimo: Optional[int] = None
    imagen_url: Optional[str] = None
    estado: bool

    model_config = {"from_attributes": True}


class ProductoListResponse(BaseModel):
    items: list[ProductoItem]
    total: int
    pagina: int
    limite: int


class ProductoStockBajoItem(BaseModel):
    id_producto: int
    nombre: str
    stock_actual: int
    stock_minimo: int
    categoria: Optional[str] = None
