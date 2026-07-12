#!/usr/bin/env python3
"""Script unificado de arranque para MitrufelyPOS.

Este script automatiza los siguientes pasos:
1. Verifica si Docker está activo.
2. Levanta el backend mediante Docker Compose en segundo plano.
3. Espera a que el backend responda correctamente (saludable).
4. Crea/verifica el entorno virtual (venv) del frontend en 'frontend/.venv'.
5. Instala las dependencias necesarias de Flet y HTTPX.
6. Ejecuta el frontend nativamente en el host (abre la ventana de escritorio Flet).
"""

import os
import sys
import time
import shutil
import subprocess
import urllib.request
from pathlib import Path

# Configuración de Rutas
ROOT_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT_DIR / "frontend"
FRONTEND_VENV = FRONTEND_DIR / ".venv"
BACKEND_URL = "http://localhost:8010/docs"
MAX_WAIT_BACKEND = 60  # Segundos máximo de espera para el backend


def check_docker() -> bool:
    """Verifica si Docker está iniciado y respondiendo."""
    print("📋 [1/5] Verificando estado de Docker...")
    try:
        # Ejecuta docker info para ver si el daemon está activo
        result = subprocess.run(
            ["docker", "info"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True
        )
        if result.returncode == 0:
            print("  ✓ Docker está activo y ejecutándose.")
            return True
        else:
            print("  ❌ Docker está instalado pero el servicio (Daemon) no está activo.")
            return False
    except FileNotFoundError:
        print("  ❌ Docker no está instalado en este sistema o no se encuentra en el PATH.")
        return False


def start_backend():
    """Levanta el servicio backend en Docker Compose."""
    print("\n📋 [2/5] Levantando servicio Backend (Docker)...")
    try:
        # docker compose up -d backend
        print("  $ docker compose up -d backend")
        cmd = ["docker", "compose", "up", "-d", "backend"]
        result = subprocess.run(cmd, cwd=str(ROOT_DIR))
        if result.returncode != 0:
            print("  ❌ Error al ejecutar docker compose.")
            sys.exit(1)
        print("  ✓ Backend solicitado a levantar en segundo plano.")
    except Exception as e:
        print(f"  ❌ Error inesperado: {e}")
        sys.exit(1)


def wait_for_backend(url: str, timeout: int = MAX_WAIT_BACKEND) -> bool:
    """Espera a que el backend esté listo respondiendo en el puerto 8010."""
    print(f"\n📋 [3/5] Esperando a que el Backend esté listo en {url}...")
    start_time = time.monotonic()
    
    while time.monotonic() - start_time < timeout:
        try:
            # Intentamos realizar una petición corta a /docs
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status < 500:
                    print(f"\n  ✓ Backend listo! Respondió con estado {resp.status}")
                    return True
        except Exception:
            pass
        
        # Mostrar progreso
        elapsed = int(time.monotonic() - start_time)
        print(f"  ...esperando ({elapsed}s/{timeout}s)", end="\r", flush=True)
        time.sleep(2)
        
    print(f"\n  ⚠️ Advertencia: El Backend no respondió en {timeout}s. Intentaremos continuar...")
    return False


def setup_frontend_venv():
    """Crea el entorno virtual para el frontend e instala dependencias."""
    print("\n📋 [4/5] Configurando entorno virtual para el Frontend...")
    
    # Detectar ejecutables de pip y python según SO
    if sys.platform == "win32":
        pip_exe = FRONTEND_VENV / "Scripts" / "pip.exe"
        python_exe = FRONTEND_VENV / "Scripts" / "python.exe"
    else:
        pip_exe = FRONTEND_VENV / "bin" / "pip"
        python_exe = FRONTEND_VENV / "bin" / "python"

    # Verificar si el venv es válido si existe
    if FRONTEND_VENV.exists():
        is_valid = False
        if python_exe.exists() and pip_exe.exists():
            try:
                # Correr pip para ver si el launcher está roto o reubicado
                result = subprocess.run(
                    [str(pip_exe), "--version"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5
                )
                if result.returncode == 0:
                    is_valid = True
            except Exception:
                pass
        
        if not is_valid:
            print("  ⚠️ Entorno virtual corrupto o movido detectado. Recreándolo desde cero...")
            shutil.rmtree(str(FRONTEND_VENV), ignore_errors=True)
            # Esperar un momento a que Windows libere bloqueos de archivos
            time.sleep(1)

    # Crear venv si no existe
    if not FRONTEND_VENV.exists():
        print(f"  Creando entorno virtual en {FRONTEND_VENV}...")
        result = subprocess.run([sys.executable, "-m", "venv", str(FRONTEND_VENV)])
        if result.returncode != 0:
            print("  ❌ Error al crear el entorno virtual.")
            sys.exit(1)
        print("  ✓ Entorno virtual creado.")
    else:
        print("  ✓ Entorno virtual existente detectado.")

    # Asegurar ejecutables (por si acaso después de recreado)
    if sys.platform == "win32":
        pip_exe = FRONTEND_VENV / "Scripts" / "pip.exe"
        python_exe = FRONTEND_VENV / "Scripts" / "python.exe"
    else:
        pip_exe = FRONTEND_VENV / "bin" / "pip"
        python_exe = FRONTEND_VENV / "bin" / "python"

    if not pip_exe.exists() or not python_exe.exists():
        print("  ❌ Error: No se encontraron los ejecutables del entorno virtual.")
        sys.exit(1)

    # Instalar requerimientos
    requirements_file = FRONTEND_DIR / "requirements.txt"
    if requirements_file.exists():
        print(f"  Instalando dependencias desde {requirements_file}...")
        cmd = [str(pip_exe), "install", "-r", str(requirements_file)]
        result = subprocess.run(cmd)
        if result.returncode != 0:
            print("  ❌ Error al instalar las dependencias del frontend.")
            sys.exit(1)
        print("  ✓ Dependencias instaladas con éxito.")
    else:
        print("  ⚠️ Advertencia: No se encontró 'requirements.txt' en la carpeta frontend.")

    return python_exe


def run_frontend(python_exe: Path):
    """Ejecuta el frontend de Flet nativamente."""
    print("\n📋 [5/5] Iniciando Frontend Flet nativo...")
    main_py = FRONTEND_DIR / "main.py"
    if not main_py.exists():
        print(f"  ❌ Error: No se encontró el archivo de entrada '{main_py}'.")
        sys.exit(1)

    print(f"  $ python {main_py}")
    try:
        # Ejecutar frontend y bloquear hasta que se cierre la ventana
        # Usamos subprocess.run para bloquear y mostrar su salida en consola
        subprocess.run([str(python_exe), str(main_py)], cwd=str(FRONTEND_DIR))
        print("\n👋 El Frontend se ha cerrado.")
    except KeyboardInterrupt:
        print("\n👋 Ejecución cancelada por el usuario.")
    except Exception as e:
        print(f"  ❌ Error al ejecutar el frontend: {e}")


def main():
    print("=" * 65)
    print("           MitrufelyPOS — Arrancador Unificado")
    print("=" * 65)
    print(f"Directorio Raíz: {ROOT_DIR}\n")

    # 1. Comprobar Docker
    if not check_docker():
        print("\n❌ Error: Docker no está activo. Asegúrate de iniciar Docker Desktop.")
        print("El Backend requiere Docker para funcionar.")
        sys.exit(1)

    # 2. Levantar Backend
    start_backend()

    # 3. Esperar que Backend esté listo
    wait_for_backend(BACKEND_URL)

    # 4. Configurar venv Frontend
    python_exe = setup_frontend_venv()

    # 5. Ejecutar Frontend
    run_frontend(python_exe)


if __name__ == "__main__":
    main()
