from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.core.security import decode_access_token
from app.core.exceptions import AuthError, ForbiddenError
from app.models.usuarios import Usuario

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Usuario:
    payload = decode_access_token(credentials.credentials)
    if payload is None:
        raise AuthError("Token inválido o expirado")
    user_id = payload.get("sub")
    if user_id is None:
        raise AuthError("Token inválido")
    result = await db.execute(
        select(Usuario)
        .options(selectinload(Usuario.rol))
        .where(Usuario.id_usuario == int(user_id))
    )
    user = result.scalar_one_or_none()
    if user is None or not user.estado:
        raise AuthError("Usuario no encontrado o inactivo")
    return user


def require_role(*roles: str):
    async def role_checker(current_user: Usuario = Depends(get_current_user)):
        if current_user.rol.nombre not in roles:
            raise ForbiddenError(f"Requiere uno de los roles: {roles}")
        return current_user

    return role_checker
