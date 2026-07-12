from datetime import datetime
from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.ventas import (
    VentaCreate,
    VentaResponse,
    DetalleVentaResponse,
    MetodoPagoResponse,
    DocumentoMiniResponse,
    VentaItem,
    VentaListResponse,
    AnulacionVentaRequest,
    AnulacionVentaResponse,
)
from app.services import venta_service

router = APIRouter()


def _enum_val(v):
    """Devuelve el valor de un campo que puede ser Enum o str ya serializado."""
    if v is None:
        return None
    return v.value if hasattr(v, "value") else v


def _to_detalle(d) -> DetalleVentaResponse:
    return DetalleVentaResponse(
        id_detalle=d.id_detalle,
        id_producto=d.id_producto,
        producto=d.producto.nombre if d.producto else None,
        cantidad=d.cantidad,
        precio_unitario=d.precio_unitario,
        subtotal=d.subtotal,
    )


def _to_metodo_pago(p) -> MetodoPagoResponse:
    return MetodoPagoResponse(
        id_pago=p.id_pago,
        tipo_pago=_enum_val(p.tipo_pago),
        monto=p.monto,
        numero_operacion=p.numero_operacion,
    )


def _to_doc(doc) -> DocumentoMiniResponse:
    return DocumentoMiniResponse(
        id_documento=doc.id_documento,
        tipo_documento=_enum_val(doc.tipo_documento),
        numero_serie=doc.numero_serie,
        numero_correlativo=doc.numero_correlativo,
        receptor_numero=doc.receptor_numero,
        receptor_nombre=doc.receptor_nombre,
    )


def _to_response(v) -> VentaResponse:
    return VentaResponse(
        id_venta=v.id_venta,
        id_cliente=v.id_cliente,
        cliente=f"{v.cliente.nombres} {v.cliente.apellido_paterno} {v.cliente.apellido_materno}".strip()
        if v.cliente
        else None,
        id_usuario_cajero=v.id_usuario_cajero,
        cajero=f"{v.cajero.nombres} {v.cajero.apellidos}" if v.cajero else None,
        tipo_entrega=_enum_val(v.tipo_entrega),
        estado=_enum_val(v.estado),
        estado_pago=_enum_val(v.estado_pago),
        subtotal_productos=v.subtotal_productos,
        costo_envio=v.costo_envio,
        total_igv=v.total_igv,
        total=v.total,
        puntos_ganados=v.puntos_ganados,
        puntos_utilizados=v.puntos_utilizados,
        fecha_venta=v.fecha_venta,
        detalles=[_to_detalle(d) for d in v.detalles] if v.detalles else [],
        metodos_pago=[_to_metodo_pago(p) for p in v.metodos_pago]
        if v.metodos_pago
        else [],
        documento=_to_doc(v.documento) if v.documento else None,
    )


def _to_item(v) -> VentaItem:
    return VentaItem(
        id_venta=v.id_venta,
        id_cliente=v.id_cliente,
        cliente=f"{v.cliente.nombres} {v.cliente.apellido_paterno} {v.cliente.apellido_materno}".strip()
        if v.cliente
        else None,
        id_usuario_cajero=v.id_usuario_cajero,
        cajero=f"{v.cajero.nombres} {v.cajero.apellidos}" if v.cajero else None,
        estado=_enum_val(v.estado),
        estado_pago=_enum_val(v.estado_pago),
        total=v.total,
        puntos_ganados=v.puntos_ganados,
        fecha_venta=v.fecha_venta,
    )


@router.post("/", response_model=VentaResponse, status_code=201)
async def crear_venta(
    data: VentaCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    ip_origen = request.client.host if request.client else None
    v = await venta_service.crear_venta(db, data, current_user.id_usuario, ip_origen)
    return _to_response(v)


@router.get("/", response_model=VentaListResponse)
async def listar_ventas(
    pagina: int = Query(1, ge=1),
    limite: int = Query(20, ge=1, le=100),
    fecha_desde: datetime | None = Query(None),
    fecha_hasta: datetime | None = Query(None),
    estado: str | None = Query(None),
    id_cajero: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    ventas, total = await venta_service.listar_ventas(
        db, pagina, limite, fecha_desde, fecha_hasta, estado, id_cajero
    )
    return VentaListResponse(
        items=[_to_item(v) for v in ventas],
        total=total,
        pagina=pagina,
        limite=limite,
    )


@router.get("/{id}", response_model=VentaResponse)
async def obtener_venta(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    v = await venta_service.obtener_venta_completa(db, id)
    return _to_response(v)


@router.put("/{id}/anular", response_model=AnulacionVentaResponse)
async def anular_venta(
    id: int,
    data: AnulacionVentaRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    v = await venta_service.anular_venta(
        db, id, data.justificacion, current_user.id_usuario
    )
    return AnulacionVentaResponse(
        id_venta=v.id_venta,
        estado=_enum_val(v.estado),
        justificacion=data.justificacion,
        fecha_cambio=datetime.utcnow(),
    )


@router.get("/{id}/pagos", response_model=list[MetodoPagoResponse])
async def listar_pagos_venta(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    pagos = await venta_service.listar_pagos_venta(db, id)
    return [_to_metodo_pago(p) for p in pagos]
