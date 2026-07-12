import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import get_settings
from app.core.error_handlers import register_error_handlers
from app.models import *  # noqa: F401,F403 - required for Alembic autogenerate
from app.api.router import api_router
from app.core.scheduler import verificar_lotes_vencidos_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    # Iniciar la tarea del scheduler en segundo plano (intervalo de 1 hora)
    scheduler_task = asyncio.create_task(verificar_lotes_vencidos_loop(3600))
    yield
    # Cancelar al apagar
    scheduler_task.cancel()
    try:
        await scheduler_task
    except asyncio.CancelledError:
        pass


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="MitrufelyPOS API",
        description="Sistema POS administrativo para gestión de ventas e inventarios",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
