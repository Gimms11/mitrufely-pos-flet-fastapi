from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, field_serializer


class ReporteVentasItem(BaseModel):
    producto: Optional[str] = None
    categoria: Optional[str] = None
    cantidad_vendida: int
    total_ventas: Decimal
    ventas_count: int


class ReporteStockBajoItem(BaseModel):
    id_producto: int
    nombre: str
    categoria: Optional[str] = None
    stock_actual: int
    stock_minimo: int
    deficit: int
    precio: Decimal


class CuadreCajaItem(BaseModel):
    id_turno: int
    caja: Optional[str] = None
    usuario: Optional[str] = None
    fecha_apertura: datetime
    fecha_cierre: Optional[datetime] = None
    saldo_inicial: Decimal
    total_ingresos: Optional[Decimal] = None
    total_egresos: Optional[Decimal] = None
    saldo_esperado: Optional[Decimal] = None
    saldo_final_real: Optional[Decimal] = None
    diferencia: Optional[Decimal] = None
    cantidad_ventas: int

    @field_serializer("fecha_apertura", "fecha_cierre")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        return value.isoformat() if value else None


class TopClientePuntos(BaseModel):
    id_cliente: int
    cliente: str
    puntos_actuales: int
    total_acumulado_historico: int


class ReportePuntosResponse(BaseModel):
    puntos_acumulados: int
    puntos_canjeados: int
    puntos_expirados: int
    saldo_actual_total: int
    clientes_con_puntos: int
    top_clientes: list[TopClientePuntos] = []
