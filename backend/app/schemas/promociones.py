from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, field_serializer


class PromocionCreate(BaseModel):
    nombre: str
    porcentaje_descuento: Decimal
    costo_puntos: int = 0
    fecha_inicio: datetime
    fecha_fin: datetime


class PromocionUpdate(BaseModel):
    nombre: Optional[str] = None
    porcentaje_descuento: Optional[Decimal] = None
    costo_puntos: Optional[int] = None
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    estado: Optional[bool] = None


class PromocionResponse(BaseModel):
    id_promocion: int
    nombre: Optional[str] = None
    porcentaje_descuento: Optional[Decimal] = None
    costo_puntos: int
    fecha_inicio: Optional[datetime] = None
    fecha_fin: Optional[datetime] = None
    estado: bool

    @field_serializer("fecha_inicio", "fecha_fin")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return value.isoformat() if value else None

    model_config = {"from_attributes": True}
