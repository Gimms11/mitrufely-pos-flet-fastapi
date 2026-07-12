from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_serializer


class KardexResponse(BaseModel):
    id_movimiento: int
    id_producto: int
    producto: Optional[str] = None
    id_lote: Optional[int] = None
    id_detalle: Optional[int] = None
    id_usuario: int
    usuario: Optional[str] = None
    tipo_movimiento: str
    cantidad: int
    justificacion: Optional[str] = None
    fecha_movimiento: datetime

    @field_serializer("fecha_movimiento")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()

    model_config = {"from_attributes": True}
