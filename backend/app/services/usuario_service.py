from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from app.models.usuarios import Usuario
from app.models.roles import Rol
from app.models.logs_sistema import LogSistema
from app.core.security import hash_password
from app.core.exceptions import NotFoundError, BusinessError
from app.schemas.usuarios import UsuarioCreate, UsuarioUpdate


async def listar_usuarios(
    db: AsyncSession, rol: str | None = None, estado: bool | None = None
) -> list[Usuario]:
    query = select(Usuario).options(selectinload(Usuario.rol))
    if rol:
        query = query.join(Usuario.rol).where(Rol.nombre == rol)
    if estado is not None:
        query = query.where(Usuario.estado == estado)
    result = await db.execute(query)
    return list(result.scalars().all())


async def obtener_usuario(db: AsyncSession, id: int) -> Usuario:
    result = await db.execute(
        select(Usuario)
        .options(selectinload(Usuario.rol))
        .where(Usuario.id_usuario == id)
    )
    usuario = result.scalar_one_or_none()
    if not usuario:
        raise NotFoundError("Usuario", id)
    return usuario


async def crear_usuario(db: AsyncSession, data: UsuarioCreate) -> Usuario:
    existing = await db.execute(select(Usuario).where(Usuario.email == data.email))
    if existing.scalar_one_or_none():
        raise BusinessError("Email ya registrado")

    rol_result = await db.execute(select(Rol).where(Rol.id_rol == data.id_rol))
    rol_obj = rol_result.scalar_one_or_none()
    if not rol_obj:
        raise BusinessError("Rol no existe")

    usuario = Usuario(
        id_rol=data.id_rol,
        nombres=data.nombres,
        apellidos=data.apellidos,
        email=data.email,
        password_hash=hash_password(data.password),
        telefono=data.telefono,
        estado=data.estado,
    )
    db.add(usuario)
    await db.flush()

    log = LogSistema(
        id_usuario=usuario.id_usuario,
        modulo="usuarios",
        accion="CREAR_USUARIO",
        detalle=f"Usuario #{usuario.id_usuario} ({usuario.email}) creado con rol {rol_obj.nombre}",
    )
    db.add(log)

    await db.commit()
    await db.refresh(usuario)
    return await obtener_usuario(db, usuario.id_usuario)


async def actualizar_usuario(db: AsyncSession, id: int, data: UsuarioUpdate) -> Usuario:
    usuario = await obtener_usuario(db, id)

    update_data = data.model_dump(exclude_unset=True)

    if "email" in update_data:
        existing = await db.execute(
            select(Usuario).where(
                Usuario.email == update_data["email"],
                Usuario.id_usuario != id,
            )
        )
        if existing.scalar_one_or_none():
            raise BusinessError("Email ya registrado")

    if "id_rol" in update_data:
        rol = await db.execute(select(Rol).where(Rol.id_rol == update_data["id_rol"]))
        if not rol.scalar_one_or_none():
            raise BusinessError("Rol no existe")

    if "password" in update_data:
        update_data["password_hash"] = hash_password(update_data.pop("password"))

    for field, value in update_data.items():
        setattr(usuario, field, value)

    log = LogSistema(
        id_usuario=id,
        modulo="usuarios",
        accion="EDITAR_USUARIO",
        detalle=f"Usuario #{id} ({usuario.email}) actualizado",
    )
    db.add(log)

    await db.commit()
    await db.refresh(usuario)
    return await obtener_usuario(db, usuario.id_usuario)


async def desactivar_usuario(db: AsyncSession, id: int) -> None:
    # Contar usuarios activos en el sistema
    activos_query = select(func.count(Usuario.id_usuario)).where(Usuario.estado == True)
    activos_result = await db.execute(activos_query)
    total_activos = activos_result.scalar_one()

    usuario = await obtener_usuario(db, id)
    
    if usuario.estado and total_activos <= 1:
        raise BusinessError("No se puede desactivar el único usuario activo del sistema.")

    usuario.estado = False
    log = LogSistema(
        id_usuario=id,
        modulo="usuarios",
        accion="DESACTIVAR_USUARIO",
        detalle=f"Usuario #{id} ({usuario.email}) desactivado",
    )
    db.add(log)
    await db.commit()
