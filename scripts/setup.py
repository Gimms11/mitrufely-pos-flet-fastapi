"""Script de primera ejecucion: resetea la BD, migra, seedea y arranca.

Uso:
    python scripts/setup.py

Pasos:
    1. docker compose down -v       (destruye contenedores y volumenes)
    2. docker compose build --no-cache  (reconstruye imagenes desde cero)
    3. docker compose up -d         (levanta en background)
    4. Espera a que los servicios esten listos
    5. alembic revision --autogenerate  (genera migracion inicial)
    6. alembic upgrade head         (aplica migracion)
    7. python seed.py               (pobla datos iniciales)
    8. Muestra estado final
"""

import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen


COMPOSE_DIR = Path(__file__).resolve().parent.parent
BACKEND_URL = "http://localhost:8010"
MAX_WAIT = 60


def run(cmd: list[str]) -> int:
    print(f"\n{'=' * 60}")
    print(f"$ {' '.join(cmd)}")
    print("=" * 60)
    return subprocess.call(cmd, cwd=str(COMPOSE_DIR))


def compose_exec(service: str, cmd: list[str]) -> int:
    return run(["docker", "compose", "exec", "-T", service, *cmd])


def wait_for_service(url: str, name: str, timeout: int = MAX_WAIT) -> bool:
    print(f"\nEsperando a {name} ({url})...")
    start = time.monotonic()
    while time.monotonic() - start < timeout:
        try:
            resp = urlopen(url, timeout=3)
            if resp.status < 500:
                print(f"  {name} listo (status {resp.status})")
                return True
        except Exception:
            pass
        time.sleep(2)
        print("  .", end="", flush=True)
    print(f"\n  [ADVERTENCIA] {name} no respondio en {timeout}s")
    return False


def main():
    print("=" * 60)
    print("MitrufelyPOS — Configuracion inicial")
    print("=" * 60)
    print(f"Directorio: {COMPOSE_DIR}")

    print("\n[1/6] Derribando servicios existentes...")
    run(["docker", "compose", "down", "-v"])

    print("\n[2/6] Reconstruyendo imagenes desde cero...")
    code = run(["docker", "compose", "build", "--no-cache"])
    if code != 0:
        print("[ERROR] Fallo la construccion de imagenes.", file=sys.stderr)
        sys.exit(code)

    print("\n[3/6] Levantando servicios en background...")
    code = run(["docker", "compose", "up", "-d"])
    if code != 0:
        print("[ERROR] Fallo al levantar servicios.", file=sys.stderr)
        sys.exit(code)

    print("\n[4/6] Verificando que los servicios esten listos...")
    wait_for_service(f"{BACKEND_URL}/docs", "backend")

    print("\n[5/6] Generando y aplicando migraciones...")
    compose_exec("backend", ["alembic", "revision", "--autogenerate", "-m", "initial"])
    compose_exec("backend", ["alembic", "upgrade", "head"])

    print("\n[6/6] Poblando datos iniciales...")
    compose_exec("backend", ["python", "seed.py"])

    print("\n" + "=" * 60)
    print("Configuracion inicial completada.")
    print(f"  Backend (Swagger):  {BACKEND_URL}/docs")
    print(f"  Admin:              admin@mitrufely.pe / admin123")
    print("=" * 60)

    print("\nServicios activos:")
    run(["docker", "compose", "ps"])


if __name__ == "__main__":
    main()
