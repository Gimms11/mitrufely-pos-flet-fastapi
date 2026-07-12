# MitrufelyPOS — Arquitectura del Sistema

**Fecha:** 2026-06-08

---

## Stack tecnologico

| Capa | Tecnologia | Proposito |
|------|-----------|-----------|
| Backend API | Python 3.12 + FastAPI | API REST con documentacion Swagger automatica |
| Base de datos | PostgreSQL 16 (NeonDB cloud) | Persistencia transaccional ACID |
| ORM | SQLAlchemy 2.0 (async) | Mapeo objeto-relacional con sesiones asincronas |
| Migraciones | Alembic (autogenerate) | Versionado de esquema desde modelos SQLAlchemy |
| Autenticacion | JWT (python-jose) + bcrypt (passlib) | Tokens stateless con refresh implicito |
| Consulta DNI/RUC | API externa json.pe | Servicio HTTPS para validacion de DNI y RUC |
| Infraestructura | Docker + Docker Compose | Contenedor para backend |
| Testing | pytest + pytest-asyncio + httpx | 91 tests con SQLite en memoria |
| Frontend | Flet (Python/Flutter) | Aplicacion de escritorio Windows (Fase 6, pendiente) |

---

## Diagrama de componentes

```
┌─────────────────────────────────────────────────┐
│                    Cliente                       │
│  ┌──────────┐  ┌──────────────────────────────┐ │
│  │ Frontend │  │  API Externa (HTTP Client)    │ │
│  │  (Flet)  │  │  POST /api/v1/ventas          │ │
│  └────┬─────┘  └──────────────┬───────────────┘ │
└───────┼────────────────────────┼─────────────────┘
        │                        │
        ▼                        ▼
┌─────────────────────────────────────────────────┐
│              FastAPI (port 8010)                 │
│  ┌──────────────────────────────────────────┐   │
│  │          Middleware CORS                  │   │
│  └──────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────┐   │
│  │          JWT Auth (HTTPBearer)            │   │
│  └──────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────┐   │
│  │      Routers (14 modulos)                 │   │
│  │      ├── auth      ├── ventas             │   │
│  │      ├── usuarios  ├── documentos         │   │
│  │      ├── clientes  ├── caja               │   │
│  │      ├── categorias├── puntos             │   │
│  │      ├── productos ├── promociones        │   │
│  │      ├── lotes     ├── reportes           │   │
│  │      ├── kardex    └── logs               │   │
│  └──────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────┐   │
│  │    Servicios (14 modulos)                 │   │
│  │    Logica de negocio pura                 │   │
│  └──────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────┐   │
│  │    SQLAlchemy AsyncSession                │   │
│  │    asyncpg (driver PostgreSQL)            │   │
│  └──────────────────────────────────────────┘   │
└──────────────────────┬──────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│          PostgreSQL 16 (NeonDB Cloud)             │
│  ┌────────────┐ ┌────────────┐ ┌─────────────┐  │
│  │  19 tablas  │ │ Constraints│ │   Indices    │  │
│  │  + enums    │ │  FK, PK,   │ │  Busqueda    │  │
│  │             │ │  Unique    │ │  optimizada  │  │
│  └────────────┘ └────────────┘ └─────────────┘  │
└──────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────┐
│        API externa json.pe (HTTPS)                │
│  POST https://api.json.pe/api/dni   (Bearer token)│
│  POST https://api.json.pe/api/ruc   (Bearer token)│
│  (Consulta de DNI/RUC, requiere internet + token) │
└──────────────────────────────────────────────────┘
```

---

## Flujo de datos — Venta POS (endpoint mas complejo)

```
POST /api/v1/ventas
  │
  ├─ 1. JWT Auth ──► extrae id_usuario y rol
  │
  ├─ 2. Router ──► valida schema Pydantic (VentaCreate)
  │
  └─ 3. venta_service.crear_venta(db, data, id_usuario)
       │
       ├─ 3.1  _validar_turno_abierto()     ──► SELECT FOR UPDATE turnos_caja
       ├─ 3.2  _validar_cliente()           ──► SELECT FOR UPDATE clientes
       ├─ 3.3  _calcular_canje_puntos()     ──► valida saldo de puntos
       ├─ 3.4  _validar_stock_global()      ──► SUM(stock) lotes activos no vencidos
       ├─ 3.5  INSERT venta                 ──► flush → id_venta
       ├─ 3.6  INSERT detalles_venta        ──► uno por producto
       ├─ 3.7  _descontar_lotes_fefo()      ──► SELECT FOR UPDATE lotes (fecha_vencimiento ASC)
       │       ├─ consume multi-lote (min(stock, pendiente))
       │       ├─ actualiza lote.stock_actual
       │       ├─ actualiza producto.stock_actual
       │       └─ registra kardex VENTA por cada lote
       ├─ 3.8  INSERT metodos_pago
       ├─ 3.9  _generar_documento()         ──► SELECT FOR UPDATE serie + MAX correlativo
       ├─ 3.10 _acumular_puntos()           ──► solo BOLETA + DNI, sobre total pre-descuento
       ├─ 3.11 _registrar_canje_puntos()
       ├─ 3.12 INSERT historial_estados_venta
       ├─ 3.13 INSERT movimientos_caja (INGRESO)
       ├─ 3.14 INSERT logs_sistema
       │
       └─ COMMIT (o ROLLBACK total si cualquier paso falla)
```

---

## RBAC — Control de acceso

| Rol | Vistas | Endpoints |
|-----|--------|-----------|
| `admin` | Control total | Todos los endpoints |
| `cajero` | Ventas, clientes, caja | `/ventas/*`, `/clientes/*`, `/caja/*`, `/puntos/*`, `/promociones/GET` |
| `almacen` | Inventario | `/productos/*`, `/categorias/*`, `/lotes/*`, `/kardex/*`, `/reportes/stock-bajo`, `/promociones/GET` |
| Sin rol | Solo login | `/auth/login` |

**Mecanismo:** `Depends(require_role("admin", "cajero"))` en cada router. Sin token → 401. Token valido pero rol incorrecto → 403.

---

## FEFO (First Expired First Out)

Estrategia de despacho para productos perecibles con fecha de vencimiento.

```
Venta: 8 unidades de Producto X

Lote A: 3 unid, vence 2026-06-10  ──► consume 3 (agotado)
Lote B: 4 unid, vence 2026-06-15  ──► consume 4 (agotado)
Lote C: 10 unid, vence 2026-06-25 ──► consume 1 (queda 9)
```

**Reglas:**
- Orden: `fecha_vencimiento ASC`
- Filtros: `is_deleted=false`, `estado=ACTIVO`, `stock_actual>0`, `fecha_vencimiento > now()`
- Lock: `SELECT FOR UPDATE` sobre lotes y producto
- Deadlock prevention: detalles ordenados por `id_producto` antes de adquirir locks

---

## Kardex — Trazabilidad de inventario

Sistema **append-only** (nunca se modifica ni elimina). Cada movimiento de inventario genera un registro inmutable con trazabilidad por lote y por detalle de venta.

| Tipo | Origen | Cantidad |
|------|--------|----------|
| INGRESO | Crear lote (`POST /lotes`) | +positiva |
| VENTA | Venta POS (`POST /ventas`) | −negativa, por lote |
| MERMA | Eliminar lote (`DELETE /lotes`) | −negativa |
| AJUSTE | Anular venta o ajuste manual | ±segun caso |

---

## Transacciones — Atomicidad

Toda la creacion de venta corre en una **unica sesion SQLAlchemy**. Si cualquier paso falla:

- `BusinessError` → rollback automatico de todos los INSERTs/UPDATEs
- `IntegrityError` → rollback automatico
- No hay `try/except` que oculten errores parciales
- No quedan registros huerfanos en ninguna tabla

---

## Base de datos

### Motor
- **Produccion:** PostgreSQL 16 en NeonDB (cloud, serverless)
- **Desarrollo/Testing:** SQLite en memoria (via aiosqlite)

### Modelos (19 tablas)

| Tabla | Proposito |
|-------|-----------|
| `roles` | Catalogo de roles (admin, cajero, almacen) |
| `usuarios` | Cuentas de acceso al sistema |
| `clientes` | Clientes con DNI/RUC, puntos |
| `categorias` | Categorias de productos (soft delete) |
| `productos` | Catalogo de productos con stock |
| `lotes` | Lotes de inventario con fecha vencimiento |
| `cajas` | Cajas registradoras fisicas |
| `turnos_caja` | Apertura/cierre de turno por cajero |
| `movimientos_caja` | Ingresos/egresos durante un turno |
| `ventas` | Cabecera de venta (cliente, cajero, totales) |
| `detalles_venta` | Lineas de venta (producto, cantidad, precio) |
| `metodos_pago` | Pagos asociados a una venta |
| `documentos` | Comprobantes (boleta/factura) con correlativo |
| `historial_estados_venta` | Auditoria de cambios de estado |
| `kardex_inventario` | Trazabilidad de movimientos de stock |
| `movimientos_puntos` | Historial de puntos (acumulacion, canje, reverso) |
| `configuracion_recompensas` | Parametros del sistema de puntos |
| `promociones` | Promociones y descuentos |
| `logs_sistema` | Auditoria de acciones del sistema |

---

## Migraciones Alembic

| Revision | Descripcion |
|----------|-------------|
| `3e427ade6b29` | Initial — todas las tablas fase 0 |
| `5af715469ea7` | Initial |
| `10d11ad8c869` | Initial |
| `64dbd871166e` | Initial |
| `ca4392cdd77b` | Add soft delete rules |
| `16f6174405b1` | Add fecha to movimientos_caja (Fase 5) |

---

## Testing

- **Framework:** pytest + pytest-asyncio
- **DB:** SQLite en memoria (recreada por cada test con `scope=function`)
- **Cobertura:** 91 tests en 5 archivos
- **HTTP:** TestClient con ASGITransport (sin levantar servidor real)
- **Servicios:** Inyeccion directa de AsyncSession

---

## Docker

```yaml
servicios:
  backend:     FastAPI en puerto 8010
```

> El microservicio local `consulta-peru` fue eliminado. La consulta de DNI/RUC
> ahora se realiza contra la API externa [json.pe](https://docs.json.pe/) mediante
> `POST https://api.json.pe/api/dni` y `POST https://api.json.pe/api/ruc`,
> autenticados con Bearer token (`JSONPE_API_TOKEN` en `.env`).

Scripts de gestion: `scripts/setup.py` (primera ejecucion), `scripts/start.py` (ejecuciones posteriores).

---

## Pendientes y limitaciones

| Item | Estado |
|------|--------|
| Frontend Flet | Pendiente (Fase 6) |
| Tests de concurrencia real | SQLite no soporta FOR UPDATE. Requiere PostgreSQL. |
| API de pagos electronicos (Yape, POS) | Fuera de alcance |
| Notificaciones (email, SMS) | Fuera de alcance |
