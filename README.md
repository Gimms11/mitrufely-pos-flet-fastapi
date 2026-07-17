# MitrufelyPOS — Sistema POS Administrativo de Escritorio

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Flet](<https://img.shields.io/badge/Flet%20(Flutter)-0.25-02569B?logo=flutter&logoColor=white>)](https://flet.dev/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![JWT](https://img.shields.io/badge/JWT-Tokens-000000?logo=json-web-tokens&logoColor=white)](https://jwt.io/)

MitrufelyPOS es un sistema POS (Point of Sale) administrativo y de facturación de escritorio de alto rendimiento diseñado para la gestión de ventas, inventarios y caja de la empresa **Mitrufely**.

El sistema cuenta con un backend asíncrono robusto en **FastAPI**, persistencia en la nube mediante **PostgreSQL (NeonDB)** y un cliente de escritorio multiplataforma moderno construido con **Flet** (Flutter para Python). Además, integra servicios externos como la API de [json.pe](https://docs.json.pe/) para consultas en tiempo real de DNI y RUC.

---

## 🎯 Screenshots de la Aplicación (Muestra Visual)

_En esta sección se presentan capturas del sistema funcionando en producción:_

#### 🔐 1. Panel de Login y Control de Acceso

> ![Captura de pantalla - Login](./docs/assets/login.png)
> _Muestra la autenticación segura mediante JWT con separación de roles (Admin, Cajero, Almacén)._

#### 💻 2. Terminal de Ventas (POS) interactivo

> ![Captura de pantalla - POS](./docs/assets/POS.png)
> _Muestra la interfaz de facturación rápida, búsqueda de productos en tiempo real, selección de clientes y aplicación del algoritmo de descuento de stock._

#### 📦 3. Gestión de Inventario por Lotes y Kardex

> ![Captura de pantalla - KARDEX](./docs/assets/Kardex.png)
> _Muestra el listado de productos organizados por lotes con sus respectivas fechas de vencimiento y el historial inmutable de movimientos de stock._

#### 📊 4. Reportes y Analíticas de Caja

> ![Captura de pantalla - Caja](./docs/assets/caja.png)
> _Muestra las métricas de rendimiento del negocio, ventas diarias, balance de turnos de caja cerrados y estadísticas clave._

---

## 🚀 Desafíos Técnicos & Reglas de Negocio Complejas Resueltas

Este proyecto demuestra competencias avanzadas en ingeniería de software, diseño de base de datos e implementación de reglas de negocio complejas:

### 1. Algoritmo de Descuento de Stock FEFO (First Expired First Out)

Para evitar pérdidas por productos vencidos, cada venta realiza un descuento automático inteligente de stock a nivel de base de datos.

- **Lógica**: La API evalúa los lotes activos del producto vendido y descuenta las unidades priorizando el lote cuya **fecha de vencimiento** sea la más próxima.
- **Trazabilidad**: Cada deducción genera un movimiento inmutable en el **Kardex**, asegurando auditorías de inventario precisas en tiempo real.

### 2. Control de Turnos de Caja (Seguridad Financiera)

Para evitar descuadres de caja y robos hormiga, el sistema impone un control estricto a nivel de API:

- Ningún cajero puede procesar ventas, boletas o facturas en el terminal POS si no cuenta con un **turno de caja abierto** para la jornada.
- La API intercepta las peticiones de cobro y rechaza transacciones no autorizadas si no se asocian a un token de turno de caja activo.

### 3. Programa de Fidelización Dinámico por Puntos

Módulo automatizado que premia la lealtad del consumidor según el tipo de comprobante:

- Las ventas generadas como **Boleta** y vinculadas a un cliente con **DNI** acumulan puntos en su cuenta de cliente de forma proporcional al total de la compra.
- Las ventas registradas como **Factura** con **RUC** corporativo quedan excluidas de la acumulación de puntos por políticas impositivas.

### 4. Arquitectura Híbrida Desacoplada

- **Backend API asíncrono**: Desarrollado con FastAPI y SQLAlchemy Async, optimizando la concurrencia y el tiempo de respuesta frente a múltiples terminales POS.
- **Frontend Flet Compilable**: Construido con Flet, lo que permite ofrecer una experiencia de escritorio fluida basada en Flutter, pero empaquetada como un archivo `.exe` nativo de Windows fácil de distribuir sin necesidad de preinstalar Python en las computadoras del personal.

---

## 🛠️ Stack Tecnológico y Arquitectura

- **Backend**: Python 3.12 | FastAPI | SQLAlchemy 2.0 (ORM Asíncrono) | Alembic (Migraciones)
- **Base de Datos**: PostgreSQL 16 (NeonDB Cloud) | SQLite (para tests automatizados locales)
- **Seguridad**: Autenticación basada en JWT (JSON Web Tokens) | Hashes de contraseña con Bcrypt (passlib)
- **Frontend**: Flet 0.25 (Framework Python/Flutter para interfaz nativa) | HTTPX (Cliente HTTP asíncrono)
- **Infraestructura**: Docker | Docker Compose | Scripts automatizados de Python

---

## 📂 Estructura del Repositorio

La arquitectura del proyecto está estructurada limpiamente para separar responsabilidades y facilitar la mantenibilidad:

```text
├── backend/                  # API Backend (FastAPI)
│   ├── app/
│   │   ├── api/              # Rutas y controladores REST (Autenticación, POS, Lotes, Caja)
│   │   ├── core/             # Configuración del sistema, base de datos y seguridad
│   │   ├── models/           # Modelos de base de datos SQLAlchemy (Relacional)
│   │   └── schemas/          # Validación y serialización de datos con Pydantic
│   ├── alembic/              # Historial de versiones y migraciones de BD
│   ├── tests/                # Suite de pruebas automatizadas
│   ├── Dockerfile            # Construcción de imagen Docker del Backend
│   ├── seed.py               # Poblador inicial de base de datos de prueba
│   └── requirements.txt      # Dependencias del Backend
├── frontend/                 # Aplicación Cliente de Escritorio (Flet)
│   ├── app/
│   │   ├── services/         # Cliente HTTP (HTTPX) y consumo de la API REST
│   │   ├── stores/           # Manejador de estado global de la GUI
│   │   └── views/            # Vistas gráficas (Login, POS, Inventarios, Caja)
│   ├── main.py               # Punto de entrada de la interfaz Flet
│   ├── Dockerfile            # Configuración Docker (Despliegue opcional)
│   └── requirements.txt      # Dependencias del Frontend (Flet, HTTPX)
├── scripts/                  # Scripts de automatización de desarrollo
│   ├── setup.py              # Primera inicialización (Down, build, up, migrations, seeds)
│   └── start.py              # Arranque rápido del backend en Docker
├── docs/                     # Documentación del sistema y manuales de usuario
├── run_project.py            # Arrancador unificado multiplataforma (Recomendado)
└── docker-compose.yml        # Orquestación de contenedores del proyecto
```

---

## ⚡ Guía de Despliegue y Ejecución Rápida

Sigue estos pasos para levantar el entorno de desarrollo completo en minutos.

### 1. Variables de Entorno

Copia el archivo de ejemplo en la raíz del proyecto:

```bash
cp .env.example .env
```

Edita el archivo `.env` configurando tus credenciales de base de datos de NeonDB y tu token de la API json.pe:

```env
DATABASE_URL=postgresql+asyncpg://neondb_owner:TU_PASSWORD@ep-TU-INSTANCIA.neon.tech/neondb?ssl=require
SECRET_KEY=TU_LLAVE_SECRETA_DE_32_CARACTERES
JSONPE_API_TOKEN=TU_TOKEN_DE_JSON_PE
FRONTEND_API_URL=http://localhost:8010/api/v1
```

### 2. Ejecución Automática (Recomendada)

Si tienes **Docker Desktop** activo, puedes levantar el backend en Docker y arrancar el frontend localmente en un solo paso:

```bash
python run_project.py
```

> [!TIP]
> Este script inteligente verificará el estado de Docker, levantará la base de datos y la API, esperará a que el servidor responda, y finalmente creará un entorno virtual limpio (`.venv`) en la carpeta `/frontend` para lanzar la GUI de escritorio Flet de forma nativa.

### 3. Ejecución por Pasos Separados (Manual)

#### A. Iniciar el Backend (Docker)

```bash
# Configuración inicial (Crea base de datos, aplica migraciones y carga datos seed)
python scripts/setup.py

# Ejecuciones posteriores (Solo levantar contenedores)
python scripts/start.py
```

#### B. Iniciar el Frontend (Nativo)

```bash
cd frontend
python -m venv .venv
.venv\Scripts\activate      # En Windows
source .venv/bin/activate   # En Linux/macOS
pip install -r requirements.txt
python main.py
```

---

## 📦 Compilación y Distribución del Frontend

Para distribuir el frontend a computadoras de cajeros o administradores como un ejecutable independiente de Windows (`.exe`), sin requerir instalar Python en ellas:

1. Instala PyInstaller en tu entorno virtual del frontend:
   ```bash
   pip install pyinstaller flet
   ```
2. Compila la aplicación a un ejecutable:
   ```bash
   flet pack main.py --name "MitrufelyPOS"
   ```
3. Copia el archivo ejecutable resultante en `dist/MitrufelyPOS.exe` a cualquier PC con Windows compatible para usar la aplicación directamente conectada a la API.

---

## 👥 Roles, Permisos y Credenciales de Prueba

La interfaz del cliente (sidebar y vistas) se adapta de forma dinámica de acuerdo con el rol del usuario autenticado mediante el JWT:

| Rol         | Usuario de Prueba (Seed) | Contraseña           | Vistas y Permisos Permitidos                                                                           |
| :---------- | :----------------------- | :------------------- | :----------------------------------------------------------------------------------------------------- |
| **admin**   | `admin@mitrufely.pe`     | `admin123`           | Control total: CRUD de usuarios, productos, lotes, caja, clientes, reportes y métricas.                |
| **cajero**  | _Crear en Usuarios_      | _Definida por admin_ | Operación de ventas en el terminal POS, creación de clientes, y control de caja (su turno).            |
| **almacen** | _Crear en Usuarios_      | _Definida por admin_ | Control de inventario: Gestión de productos, categorías, ingresos de lotes y visualización del Kardex. |

---

## 🛡️ Apartado Técnico para Desarrolladores

### 1. Migraciones de Base de Datos con Alembic

Si modificas los modelos de base de datos en `backend/app/models/`:

```bash
# Generar nueva migración
docker compose exec backend alembic revision --autogenerate -m "descripcion_del_cambio"

# Aplicar migración en la base de datos cloud
docker compose exec backend alembic upgrade head
```

### 2. Poblar Datos de Prueba (Seed) Manual

Si necesitas restaurar los datos semilla (usuarios, productos de prueba, categorías):

```bash
# Vía Docker
docker compose exec backend python seed.py

# Vía Local Nativa
cd backend
python seed.py
```
