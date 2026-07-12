# Fase 0 — Scaffolding

**Estado:** Completada

## Objetivo

Montar la estructura base del proyecto: Docker Compose con 2 servicios (backend y frontend), modelos de base de datos (19 tablas), Alembic para migraciones, scripts de arranque y datos seed.

## Que se construyo

### Estructura del proyecto

```
mitrufely-pos/
├── docker-compose.yml
├── .env.example
├── README.md
├── scripts/
│   ├── setup.py            ← Primera vez: reset, migrate, seed
│   └── start.py            ← Continuar ejecucion
├── backend/
│   ├── Dockerfile           (python:3.12-slim)
│   ├── requirements.txt     (FastAPI, SQLAlchemy, Alembic, etc.)
│   ├── seed.py              (roles, admin, caja, recompensas)
│   ├── alembic.ini
│   ├── alembic/
│   └── app/
│       ├── main.py          (FastAPI app factory)
│       ├── core/            (config, database, security, deps, exceptions)
│       ├── models/          (19 tablas SQLAlchemy)
│       ├── schemas/         (vacio — pendiente)
│       ├── api/v1/          (routers)
│       └── services/        (vacio — pendiente)
└── frontend/
    ├── main.py
    └── app/
```

> Nota: La consulta de DNI/RUC ya no requiere un microservicio local. Se realiza
> contra la API externa [json.pe](https://docs.json.pe/) desde el backend (Fase 3).

### Docker Compose

2 servicios en un solo `docker-compose.yml`:

| Servicio | Puerto | Build | Descripcion |
|---|---|---|---|
| `backend` | 8010 | `./backend` | FastAPI + hot reload |
| `frontend` | — | `./frontend` | Flet (perfil `full`) |

> La consulta de DNI/RUC se realiza contra la API externa json.pe (HTTPS),
> por lo que no se incluye ningun servicio local para ello.

### Modelos SQLAlchemy (19 tablas)

| Tabla | Modelo |
|---|---|
| `roles` | Rol |
| `usuarios` | Usuario |
| `clientes` | Cliente |
| `categorias` | Categoria |
| `productos` | Producto |
| `lotes` | Lote |
| `promociones` | Promocion |
| `ventas` | Venta |
| `detalles_venta` | DetalleVenta |
| `historial_estados_venta` | HistorialEstadoVenta |
| `metodos_pago` | MetodoPago |
| `documentos` | Documento |
| `kardex_inventario` | KardexInventario |
| `cajas` | Caja |
| `turnos_caja` | TurnoCaja |
| `movimientos_caja` | MovimientoCaja |
| `logs_sistema` | LogSistema |
| `configuracion_recompensas` | ConfiguracionRecompensas |
| `movimientos_puntos` | MovimientoPuntos |

Todos los enums definidos en `backend/app/models/enums.py`.

### Core

| Archivo | Proposito |
|---|---|
| `config.py` | Settings con pydantic-settings desde `.env` |
| `database.py` | Engine async, sessionmaker, Base, get_db |
| `security.py` | hash_password, verify_password, JWT create/decode |
| `dependencies.py` | get_current_user, require_role |
| `exceptions.py` | AppError, NotFoundError, BusinessError, AuthError, ForbiddenError |
| `error_handlers.py` | Handler global para excepciones personalizadas |

### Scripts

| Script | Uso |
|---|---|
| `python scripts/setup.py` | Primera vez: destroy, build, migrate, seed |
| `python scripts/start.py` | Continuar: `docker compose up --build` |

### Seed data

- **Roles:** admin, cajero, almacen
- **Admin:** admin@mitrufely.pe / admin123
- **Caja Principal:** activa
- **Configuracion Recompensas:** tasa 0.05, limite 10000 pts, expiracion 365 dias

### Alembic

- Configurado para async (SQLAlchemy 2.0)
- Autogenerate desde modelos
- `alembic/versions/.gitkeep` (migraciones se generan en setup.py)
