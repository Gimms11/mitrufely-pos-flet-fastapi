from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.documentos import DocumentoResponse
from app.services import documento_service
from app.utils.serials import enum_val

router = APIRouter()


def _to_doc_response(doc) -> DocumentoResponse:
    return DocumentoResponse(
        id_documento=doc.id_documento,
        id_venta=doc.id_venta,
        tipo_documento=enum_val(doc.tipo_documento),
        numero_serie=doc.numero_serie,
        numero_correlativo=doc.numero_correlativo,
        receptor_numero=doc.receptor_numero,
        receptor_nombre=doc.receptor_nombre,
        receptor_direccion=doc.receptor_direccion,
        fecha_generacion=doc.fecha_generacion,
    )


@router.get("/{id}", response_model=DocumentoResponse)
async def obtener_documento(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    doc = await documento_service.obtener_documento(db, id)
    return _to_doc_response(doc)


@router.get("/venta/{id_venta}", response_model=DocumentoResponse)
async def obtener_documento_por_venta(
    id_venta: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    doc = await documento_service.obtener_documento_por_venta(db, id_venta)
    return _to_doc_response(doc)
