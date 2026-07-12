from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, field_serializer, Field


class TurnoAbrirRequest(BaseModel):
    id_caja: int
    saldo_inicial: Decimal = Field(..., ge=0)


class TurnoCerrarRequest(BaseModel):
    saldo_final_real: Decimal


class MovimientoCajaCreate(BaseModel):
    tipo: str
    monto: Decimal = Field(..., gt=0)
    descripcion: Optional[str] = None


class MovimientoCajaResponse(BaseModel):
    id_movimiento_caja: int
    id_turno: int
    tipo: str
    monto: Decimal
    descripcion: Optional[str] = None
    fecha: datetime

    @field_serializer("fecha")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()

    model_config = {"from_attributes": True}


class TurnoResponse(BaseModel):
    id_turno: int
    id_caja: int
    caja: Optional[str] = None
    id_usuario: int
    usuario: Optional[str] = None
    fecha_apertura: datetime
    fecha_cierre: Optional[datetime] = None
    saldo_inicial: Decimal
    saldo_final_real: Optional[Decimal] = None
    total_ingresos: Optional[Decimal] = None
    total_egresos: Optional[Decimal] = None
    saldo_esperado: Optional[Decimal] = None
    diferencia: Optional[Decimal] = None
    estado: str

    @field_serializer("fecha_apertura", "fecha_cierre")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return value.isoformat() if value else None

    model_config = {"from_attributes": True}


class TurnoListResponse(BaseModel):
    items: list[TurnoResponse]
    total: int
    pagina: int
    limite: int
class CajaResponse(BaseModel):
    id_caja: int
    nombre: str
    estado: bool

    model_config = {"from_attributes": True}


class CajaCreate(BaseModel):
    nombre: str

