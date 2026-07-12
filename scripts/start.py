"""Script de arranque: levanta los servicios para continuar la ejecucion.

Uso:
    python scripts/start.py

Equivalente a:
    docker compose up --build
"""

import subprocess
import sys
from pathlib import Path


COMPOSE_DIR = Path(__file__).resolve().parent.parent


def run(cmd: list[str]) -> int:
    print(f"\n{'=' * 60}")
    print(f"$ {' '.join(cmd)}")
    print("=" * 60)
    return subprocess.call(cmd, cwd=str(COMPOSE_DIR))


def main():
    print("MitrufelyPOS — Levantando servicios...")
    print(f"Directorio: {COMPOSE_DIR}")

    code = run(["docker", "compose", "up", "--build"])
    if code != 0:
        print("\n[ERROR] Fallo al levantar los servicios.", file=sys.stderr)
        sys.exit(code)

    print("\nServicios activos:")
    run(["docker", "compose", "ps"])


if __name__ == "__main__":
    main()
