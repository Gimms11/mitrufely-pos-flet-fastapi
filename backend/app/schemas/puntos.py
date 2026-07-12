from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, field_serializer


class CanjeRequest(BaseModel):
    id_cliente: int
    puntos_a_usar: int


class CanjeResponse(BaseModel):
    puntos_usados: int
    descuento_obtenido: Decimal
    puntos_restantes: int


class MovimientoPuntosResponse(BaseModel):
    id_movimiento_punto: int
    tipo_movimiento: str
    cantidad: int
    saldo_puntos_resultante: int
    id_venta: Optional[int] = None
    fecha_movimiento: datetime
    fecha_expiracion: Optional[datetime] = None
    justificacion: Optional[str] = None

    @field_serializer("fecha_movimiento", "fecha_expiracion")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return value.isoformat() if value else None

    model_config = {"from_attributes": True}


class ClientePuntosResponse(BaseModel):
    id_cliente: int
    cliente: str
    puntos_actuales: int
    movimientos: list[MovimientoPuntosResponse] = []
