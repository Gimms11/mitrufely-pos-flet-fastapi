from datetime import datetime
from decimal import Decimal
from typing import Optional
from pydantic import BaseModel, field_serializer


class DetalleVentaCreate(BaseModel):
    id_producto: int
    cantidad: int
    precio_unitario: Decimal


class MetodoPagoCreate(BaseModel):
    tipo_pago: str
    monto: Decimal
    numero_operacion: Optional[str] = None


class VentaCreate(BaseModel):
    id_cliente: int
    tipo_entrega: str
    detalles: list[DetalleVentaCreate]
    metodos_pago: list[MetodoPagoCreate]
    tipo_documento: str
    usar_puntos: int = 0
    id_promocion: Optional[int] = None
    direccion_envio: Optional[str] = None
    referencia_envio: Optional[str] = None


class DetalleVentaResponse(BaseModel):
    id_detalle: int
    id_producto: int
    producto: Optional[str] = None
    cantidad: int
    precio_unitario: Decimal
    subtotal: Decimal

    model_config = {"from_attributes": True}


class MetodoPagoResponse(BaseModel):
    id_pago: int
    tipo_pago: str
    monto: Decimal
    numero_operacion: Optional[str] = None

    model_config = {"from_attributes": True}


class DocumentoMiniResponse(BaseModel):
    id_documento: int
    tipo_documento: str
    numero_serie: str
    numero_correlativo: str
    receptor_numero: str
    receptor_nombre: str

    model_config = {"from_attributes": True}


class VentaResponse(BaseModel):
    id_venta: int
    id_cliente: int
    cliente: Optional[str] = None
    id_usuario_cajero: int
    cajero: Optional[str] = None
    tipo_entrega: str
    estado: str
    estado_pago: str
    subtotal_productos: Decimal
    costo_envio: Decimal
    total_igv: Decimal
    total: Decimal
    puntos_ganados: int
    puntos_utilizados: int
    fecha_venta: datetime
    detalles: list[DetalleVentaResponse] = []
    metodos_pago: list[MetodoPagoResponse] = []
    documento: Optional[DocumentoMiniResponse] = None

    @field_serializer("fecha_venta")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()

    model_config = {"from_attributes": True}


class VentaItem(BaseModel):
    id_venta: int
    id_cliente: int
    cliente: Optional[str] = None
    id_usuario_cajero: int
    cajero: Optional[str] = None
    estado: str
    estado_pago: str
    total: Decimal
    puntos_ganados: int
    fecha_venta: datetime

    @field_serializer("fecha_venta")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()

    model_config = {"from_attributes": True}


class VentaListResponse(BaseModel):
    items: list[VentaItem]
    total: int
    pagina: int
    limite: int


class AnulacionVentaRequest(BaseModel):
    justificacion: str


class AnulacionVentaResponse(BaseModel):
    id_venta: int
    estado: str
    justificacion: str
    fecha_cambio: datetime

    @field_serializer("fecha_cambio")
    def serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()
