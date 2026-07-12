from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from app.core.database import get_db
from app.core.security import verify_password, create_access_token
from app.core.exceptions import AuthError
from app.core.dependencies import get_current_user
from app.models.usuarios import Usuario
from pydantic import BaseModel, EmailStr

router = APIRouter()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    nombre: str
    rol: str


class MeResponse(BaseModel):
    id_usuario: int
    nombres: str
    apellidos: str
    email: str
    rol: str

    model_config = {"from_attributes": True}


@router.post("/login", response_model=LoginResponse)
async def login(data: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Usuario)
        .options(selectinload(Usuario.rol))
        .where(Usuario.email == data.email)
    )
    user = result.scalar_one_or_none()
    if not user or not verify_password(data.password, user.password_hash):
        raise AuthError("Credenciales inválidas")
    if not user.estado:
        raise AuthError("Usuario inactivo. Contacte al administrador.")

    user.ultimo_acceso = datetime.utcnow()
    await db.commit()

    token = create_access_token({"sub": str(user.id_usuario), "rol": user.rol.nombre})
    return LoginResponse(
        access_token=token,
        user_id=user.id_usuario,
        nombre=f"{user.nombres} {user.apellidos}",
        rol=user.rol.nombre,
    )


@router.get("/me", response_model=MeResponse)
async def me(current_user: Usuario = Depends(get_current_user)):
    return MeResponse(
        id_usuario=current_user.id_usuario,
        nombres=current_user.nombres,
        apellidos=current_user.apellidos,
        email=current_user.email,
        rol=current_user.rol.nombre,
    )
