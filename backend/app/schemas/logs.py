from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_serializer


class LogResponse(BaseModel):
    id_log: int
    id_usuario: int
    usuario: Optional[str] = None
    modulo: str
    accion: str
    detalle: Optional[str] = None
    ip_origen: Optional[str] = None
    fecha: datetime

    @field_serializer("fecha")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()

    model_config = {"from_attributes": True}


class LogListResponse(BaseModel):
    items: list[LogResponse]
    total: int
    pagina: int
    limite: int
