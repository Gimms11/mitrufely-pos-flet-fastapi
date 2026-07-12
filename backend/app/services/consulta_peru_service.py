"""Integración con la API de json.pe para consulta de DNI y RUC.

Documentación: https://docs.json.pe/
Reemplaza al antiguo microservicio local `consulta-peru`.
"""

import httpx
from app.core.config import get_settings


def _headers() -> dict[str, str]:
    settings = get_settings()
    return {
        "Authorization": f"Bearer {settings.JSONPE_API_TOKEN}",
        "Content-Type": "application/json",
    }


async def consultar_dni(dni: str) -> dict | None:
    """Consulta los datos de una persona por DNI usando json.pe.

    Retorna un dict con las claves: dni, nombres, apellido_paterno,
    apellido_materno, direccion; o None si la consulta falla.
    """
    settings = get_settings()
    base_url = settings.JSONPE_API_URL.rstrip("/")
    url = f"{base_url}/dni"
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            response = await client.post(url, json={"dni": dni}, headers=_headers())
        except httpx.RequestError:
            return None

    if response.status_code != 200:
        return None

    body = response.json()
    if not body.get("success"):
        return None

    data = body.get("data") or {}
    return {
        "dni": data.get("numero", dni),
        "nombres": data.get("nombres", ""),
        "apellido_paterno": data.get("apellido_paterno", ""),
        "apellido_materno": data.get("apellido_materno", ""),
        "direccion": data.get("direccion_completa") or data.get("direccion"),
    }


async def consultar_ruc(ruc: str) -> dict | None:
    """Consulta los datos de una empresa por RUC usando json.pe.

    Retorna un dict con las claves: ruc, razon_social, direccion, estado;
    o None si la consulta falla.
    """
    settings = get_settings()
    base_url = settings.JSONPE_API_URL.rstrip("/")
    url = f"{base_url}/ruc"
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            response = await client.post(url, json={"ruc": ruc}, headers=_headers())
        except httpx.RequestError:
            return None

    if response.status_code != 200:
        return None

    body = response.json()
    if not body.get("success"):
        return None

    data = body.get("data") or {}
    return {
        "ruc": data.get("ruc", ruc),
        "razon_social": data.get("nombre_o_razon_social", ""),
        "direccion": data.get("direccion_completa") or data.get("direccion"),
        "estado": data.get("estado"),
    }
