from datetime import date
from typing import Optional
from pydantic import BaseModel


class ClienteCreate(BaseModel):
    tipo_documento: str
    numero_documento: str
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[str] = None
    direccion: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    referencia: Optional[str] = None


class ClienteUpdate(BaseModel):
    tipo_documento: Optional[str] = None
    numero_documento: Optional[str] = None
    nombres: Optional[str] = None
    apellido_paterno: Optional[str] = None
    apellido_materno: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[str] = None
    direccion: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    referencia: Optional[str] = None


class ClienteItem(BaseModel):
    id_cliente: int
    tipo_documento: str
    numero_documento: str
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[str] = None
    direccion: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    puntos_actuales: int

    model_config = {"from_attributes": True}


class ClienteResponse(BaseModel):
    id_cliente: int
    tipo_documento: str
    numero_documento: str
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    fecha_nacimiento: Optional[date] = None
    sexo: Optional[str] = None
    direccion: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    referencia: Optional[str] = None
    puntos_actuales: int

    model_config = {"from_attributes": True}


class ClienteListResponse(BaseModel):
    items: list[ClienteItem]
    total: int
    pagina: int
    limite: int


class ConsultaDNICliente(BaseModel):
    tipo_documento: Optional[str] = None
    numero_documento: Optional[str] = None
    nombres: Optional[str] = None
    apellido_paterno: Optional[str] = None
    apellido_materno: Optional[str] = None
    sexo: Optional[str] = None
    fecha_nacimiento: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    puntos_actuales: Optional[int] = None


class ConsultaDNIResponse(BaseModel):
    fuente: str
    cliente: Optional[ConsultaDNICliente] = None


class ConsultaRUCEmpresa(BaseModel):
    ruc: Optional[str] = None
    razon_social: Optional[str] = None
    direccion: Optional[str] = None
    estado: Optional[str] = None


class ConsultaRUCResponse(BaseModel):
    fuente: str
    empresa: Optional[ConsultaRUCEmpresa] = None
