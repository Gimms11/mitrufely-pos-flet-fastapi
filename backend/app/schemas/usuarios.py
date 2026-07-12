from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_serializer


class UsuarioCreate(BaseModel):
    id_rol: int
    nombres: str
    apellidos: str
    email: EmailStr
    password: str
    telefono: Optional[str] = None
    estado: bool = True


class UsuarioUpdate(BaseModel):
    id_rol: Optional[int] = None
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    telefono: Optional[str] = None
    estado: Optional[bool] = None


class UsuarioResponse(BaseModel):
    id_usuario: int
    id_rol: int
    rol: str
    nombres: str
    apellidos: str
    email: str
    telefono: Optional[str] = None
    estado: bool
    fecha_creacion: datetime
    ultimo_acceso: Optional[datetime] = None

    @field_serializer("fecha_creacion", "ultimo_acceso")
    def serialize_datetime(self, value: datetime | None) -> str | None:
        if value is None:
            return None
        return value.isoformat()

    model_config = {"from_attributes": True}
