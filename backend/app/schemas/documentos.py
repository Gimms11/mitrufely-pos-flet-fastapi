from datetime import datetime
from typing import Optional
from pydantic import BaseModel, field_serializer


class DocumentoResponse(BaseModel):
    id_documento: int
    id_venta: int
    tipo_documento: str
    numero_serie: str
    numero_correlativo: str
    receptor_numero: str
    receptor_nombre: str
    receptor_direccion: Optional[str] = None
    fecha_generacion: datetime

    @field_serializer("fecha_generacion")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()

    model_config = {"from_attributes": True}
