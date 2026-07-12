from decimal import Decimal
from typing import Optional
from pydantic import BaseModel


class ConfigRecompensasUpdate(BaseModel):
    tasa_conversion: Decimal
    limite_puntos_billetera: int
    dias_expiracion: int


class ConfigRecompensasResponse(BaseModel):
    id_config: int
    tasa_conversion: Decimal
    limite_puntos_billetera: int
    dias_expiracion: int
    estado: bool

    model_config = {"from_attributes": True}
