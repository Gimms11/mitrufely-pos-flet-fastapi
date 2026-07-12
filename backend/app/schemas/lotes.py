from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_serializer


class LoteCreate(BaseModel):
    id_producto: int
    fecha_vencimiento: datetime
    cantidad_inicial: int
    fecha_ingreso: Optional[datetime] = None


class LoteUpdate(BaseModel):
    fecha_ingreso: Optional[datetime] = None
    fecha_vencimiento: Optional[datetime] = None
    estado: Optional[str] = None


class LoteResponse(BaseModel):
    id_lote: int
    id_producto: int
    producto: Optional[str] = None
    fecha_ingreso: datetime
    fecha_vencimiento: datetime
    cantidad_inicial: int
    stock_actual: int
    estado: Optional[str] = None

    @field_serializer("fecha_ingreso", "fecha_vencimiento")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()

    model_config = {"from_attributes": True}
