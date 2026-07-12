from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.dependencies import require_role
from app.schemas.usuarios import UsuarioCreate, UsuarioUpdate, UsuarioResponse
from app.services import usuario_service

router = APIRouter()


@router.get("/", response_model=list[UsuarioResponse])
async def listar_usuarios(
    rol: str | None = Query(None),
    estado: bool | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    usuarios = await usuario_service.listar_usuarios(db, rol, estado)
    return [
        UsuarioResponse(
            id_usuario=u.id_usuario,
            id_rol=u.id_rol,
            rol=u.rol.nombre,
            nombres=u.nombres,
            apellidos=u.apellidos,
            email=u.email,
            telefono=u.telefono,
            estado=u.estado,
            fecha_creacion=u.fecha_creacion,
            ultimo_acceso=u.ultimo_acceso,
        )
        for u in usuarios
    ]


@router.get("/{id}", response_model=UsuarioResponse)
async def obtener_usuario(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    u = await usuario_service.obtener_usuario(db, id)
    return UsuarioResponse(
        id_usuario=u.id_usuario,
        id_rol=u.id_rol,
        rol=u.rol.nombre,
        nombres=u.nombres,
        apellidos=u.apellidos,
        email=u.email,
        telefono=u.telefono,
        estado=u.estado,
        fecha_creacion=u.fecha_creacion,
        ultimo_acceso=u.ultimo_acceso,
    )


@router.post("/", response_model=UsuarioResponse, status_code=201)
async def crear_usuario(
    data: UsuarioCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    u = await usuario_service.crear_usuario(db, data)
    return UsuarioResponse(
        id_usuario=u.id_usuario,
        id_rol=u.id_rol,
        rol=u.rol.nombre,
        nombres=u.nombres,
        apellidos=u.apellidos,
        email=u.email,
        telefono=u.telefono,
        estado=u.estado,
        fecha_creacion=u.fecha_creacion,
        ultimo_acceso=u.ultimo_acceso,
    )


@router.put("/{id}", response_model=UsuarioResponse)
async def actualizar_usuario(
    id: int,
    data: UsuarioUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    u = await usuario_service.actualizar_usuario(db, id, data)
    return UsuarioResponse(
        id_usuario=u.id_usuario,
        id_rol=u.id_rol,
        rol=u.rol.nombre,
        nombres=u.nombres,
        apellidos=u.apellidos,
        email=u.email,
        telefono=u.telefono,
        estado=u.estado,
        fecha_creacion=u.fecha_creacion,
        ultimo_acceso=u.ultimo_acceso,
    )


@router.delete("/{id}")
async def desactivar_usuario(
    id: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
):
    await usuario_service.desactivar_usuario(db, id)
    return {"detail": "Usuario desactivado"}
