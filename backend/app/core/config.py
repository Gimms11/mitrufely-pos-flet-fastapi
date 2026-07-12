import os
from pathlib import Path
from pydantic_settings import BaseSettings
from functools import lru_cache


def _find_env_file() -> str:
    env_path = Path(".env")
    if env_path.exists():
        return str(env_path)
    parent_env = Path("..") / ".env"
    if parent_env.exists():
        return str(parent_env.resolve())
    return ".env"


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480
    # API externa json.pe (sustituye al antiguo microservicio consulta-peru)
    JSONPE_API_URL: str = "https://api.json.pe/api"
    JSONPE_API_TOKEN: str = ""
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    FRONTEND_API_URL: str = "http://localhost:8000/api/v1"
    LOG_LEVEL: str = "INFO"
    IGV_RATE: float = 0.18

    model_config = {
        "env_file": _find_env_file(),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


@lru_cache
def get_settings() -> Settings:
    return Settings()
