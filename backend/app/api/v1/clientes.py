from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.clientes import (
    ClienteCreate,
    ClienteUpdate,
    ClienteResponse,
    ClienteListResponse,
    ClienteItem,
    ConsultaDNIResponse,
    ConsultaDNICliente,
    ConsultaRUCResponse,
    ConsultaRUCEmpresa,
)
from app.services import cliente_service
from app.services.consulta_peru_service import consultar_dni, consultar_ruc
from app.utils.serials import enum_val
from app.models.clientes import Cliente
from app.models.enums import TipoDocumentoCliente
from sqlalchemy import select

router = APIRouter()


@router.get("/", response_model=ClienteListResponse)
async def listar_clientes(
    pagina: int = Query(1, ge=1),
    limite: int = Query(20, ge=1, le=100),
    q: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero", "almacen")),
):
    clientes, total = await cliente_service.listar_clientes(db, pagina, limite, q)
    items = [ClienteItem.model_validate(c) for c in clientes]
    return ClienteListResponse(items=items, total=total, pagina=pagina, limite=limite)


@router.get("/buscar/{documento}", response_model=ClienteResponse)
async def buscar_cliente_por_documento(
    documento: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero", "almacen")),
):
    cliente = await cliente_service.buscar_cliente_por_documento(db, documento)
    return ClienteResponse.model_validate(cliente)


@router.get("/{id}", response_model=ClienteResponse)
async def obtener_cliente(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero", "almacen")),
):
    cliente = await cliente_service.obtener_cliente(db, id)
    return ClienteResponse.model_validate(cliente)


@router.post("/", response_model=ClienteResponse, status_code=201)
async def crear_cliente(
    data: ClienteCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    cliente = await cliente_service.crear_cliente(db, data)
    return ClienteResponse.model_validate(cliente)


@router.put("/{id}", response_model=ClienteResponse)
async def actualizar_cliente(
    id: int,
    data: ClienteUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    cliente = await cliente_service.actualizar_cliente(db, id, data)
    return ClienteResponse.model_validate(cliente)


@router.delete("/{id}")
async def eliminar_cliente(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero")),
):
    await cliente_service.soft_delete_cliente(db, id)
    return {"detail": "Cliente eliminado"}


@router.get("/consultar-dni/{dni}", response_model=ConsultaDNIResponse)
async def consultar_dni_endpoint(
    dni: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero", "almacen")),
):
    result = await db.execute(
        select(Cliente).where(
            Cliente.tipo_documento == TipoDocumentoCliente.DNI,
            Cliente.numero_documento == dni,
            Cliente.is_deleted == False,
        )
    )
    cliente = result.scalar_one_or_none()

    if cliente:
        return ConsultaDNIResponse(
            fuente="bd",
            cliente=ConsultaDNICliente(
                tipo_documento=enum_val(cliente.tipo_documento),
                numero_documento=cliente.numero_documento,
                nombres=cliente.nombres,
                apellido_paterno=cliente.apellido_paterno,
                apellido_materno=cliente.apellido_materno,
                sexo=enum_val(cliente.sexo),
                fecha_nacimiento=str(cliente.fecha_nacimiento)
                if cliente.fecha_nacimiento
                else None,
                direccion=cliente.direccion,
                telefono=cliente.telefono,
                puntos_actuales=cliente.puntos_actuales,
            ),
        )

    api_data = await consultar_dni(dni)
    if api_data:
        return ConsultaDNIResponse(
            fuente="reniec",
            cliente=ConsultaDNICliente(
                tipo_documento="DNI",
                numero_documento=api_data.get("dni"),
                nombres=api_data.get("nombres"),
                apellido_paterno=api_data.get("apellido_paterno"),
                apellido_materno=api_data.get("apellido_materno"),
                sexo=api_data.get("sexo"),
                fecha_nacimiento=api_data.get("fecha_nacimiento"),
                direccion=api_data.get("domicilio"),
                telefono=api_data.get("telefono"),
            ),
        )
    return ConsultaDNIResponse(fuente="no_encontrado")


@router.get("/consultar-ruc/{ruc}", response_model=ConsultaRUCResponse)
async def consultar_ruc_endpoint(
    ruc: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin", "cajero", "almacen")),
):
    result = await db.execute(
        select(Cliente).where(
            Cliente.numero_documento == ruc,
            Cliente.is_deleted == False,
        )
    )
    cliente = result.scalar_one_or_none()

    if cliente:
        return ConsultaRUCResponse(
            fuente="bd",
            empresa=ConsultaRUCEmpresa(
                ruc=cliente.numero_documento,
                razon_social=cliente.nombres,
                direccion=cliente.direccion,
            ),
        )

    api_data = await consultar_ruc(ruc)
    if api_data:
        return ConsultaRUCResponse(
            fuente="sunat",
            empresa=ConsultaRUCEmpresa(
                ruc=api_data.get("ruc"),
                razon_social=api_data.get("razon_social"),
                direccion=api_data.get("direccion"),
                estado=api_data.get("estado"),
            ),
        )
    return ConsultaRUCResponse(fuente="no_encontrado")
