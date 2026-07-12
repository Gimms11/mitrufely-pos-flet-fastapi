from fastapi import APIRouter
from app.api.v1 import (
    auth,
    usuarios,
    clientes,
    categorias,
    productos,
    lotes,
    kardex,
    ventas,
    documentos,
    caja,
    puntos,
    promociones,
    reportes,
    logs,
    config,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Autenticación"])
api_router.include_router(usuarios.router, prefix="/usuarios", tags=["Usuarios"])
api_router.include_router(clientes.router, prefix="/clientes", tags=["Clientes"])
api_router.include_router(categorias.router, prefix="/categorias", tags=["Categorias"])
api_router.include_router(productos.router, prefix="/productos", tags=["Productos"])
api_router.include_router(lotes.router, prefix="/lotes", tags=["Lotes"])
api_router.include_router(kardex.router, prefix="/kardex", tags=["Kardex"])
api_router.include_router(ventas.router, prefix="/ventas", tags=["Ventas"])
api_router.include_router(documentos.router, prefix="/documentos", tags=["Documentos"])
api_router.include_router(caja.router, prefix="/caja", tags=["Caja"])
api_router.include_router(puntos.router, prefix="/puntos", tags=["Puntos"])
api_router.include_router(
    promociones.router, prefix="/promociones", tags=["Promociones"]
)
api_router.include_router(reportes.router, prefix="/reportes", tags=["Reportes"])
api_router.include_router(logs.router, prefix="/logs", tags=["Logs"])
api_router.include_router(config.router, prefix="/config", tags=["Configuración"])
