# Fase 5 — Caja, Puntos y Reportes

**Estado:** Completado
**Depende de:** Fase 0, Fase 1, Fase 4

## Objetivo

Implementar el control de caja con turnos, el sistema de fidelizacion por puntos, y los reportes administrativos.

## Caja y Turnos

| Metodo | Ruta | Descripcion | Rol |
|---|---|---|---|
| `POST` | `/caja/abrir` | Abrir turno de caja | `admin`, `cajero` |
| `PUT` | `/caja/cerrar` | Cerrar turno (cuadre) | `admin`, `cajero` |
| `GET` | `/caja/turno-actual` | Obtener turno activo del usuario | `admin`, `cajero` |
| `GET` | `/caja/turnos` | Historial de turnos | `admin`, `cajero` |
| `GET` | `/caja/movimientos` | Movimientos del turno actual | `admin`, `cajero` |
| `POST` | `/caja/movimientos` | Registrar ingreso/egreso manual | `admin`, `cajero` |

### Apertura de turno

```json
// POST /caja/abrir
{
  "id_caja": 1,
  "saldo_inicial": 200.00
}

// Response
{
  "id_turno": 5,
  "id_caja": 1,
  "saldo_inicial": 200.00,
  "estado": "ABIERTO",
  "fecha_apertura": "2026-06-08T08:00:00"
}
```

### Cierre de turno (cuadre)

```json
// PUT /caja/cerrar
{
  "saldo_final_real": 1580.50
}

// Response
{
  "id_turno": 5,
  "saldo_inicial": 200.00,
  "total_ingresos": 1450.00,
  "total_egresos": 69.50,
  "saldo_esperado": 1580.50,
  "saldo_final_real": 1580.50,
  "diferencia": 0.00,
  "estado": "CERRADO",
  "fecha_cierre": "2026-06-08T18:00:00"
}
```

## Puntos y Promociones

| Metodo | Ruta | Descripcion | Rol |
|---|---|---|---|
| `GET` | `/puntos/cliente/{id}` | Saldo y movimientos de puntos | `admin`, `cajero` |
| `POST` | `/puntos/canjear` | Canjear puntos por descuento | `admin`, `cajero` |
| `GET` | `/promociones` | Listar promociones activas | `admin`, `cajero`, `almacen` |
| `POST` | `/promociones` | Crear promocion | `admin` |
| `PUT` | `/promociones/{id}` | Actualizar promocion | `admin` |
| `DELETE` | `/promociones/{id}` | Desactivar promocion | `admin` |

### Configuracion de recompensas

| Metodo | Ruta | Descripcion | Rol |
|---|---|---|---|
| `GET` | `/config/recompensas` | Obtener configuracion activa | `admin` |
| `PUT` | `/config/recompensas` | Actualizar tasas y limites | `admin` |

```json
// GET /config/recompensas
{
  "id_config": 1,
  "tasa_conversion": 0.05,
  "limite_puntos_billetera": 10000,
  "dias_expiracion": 365,
  "estado": true
}
```

## Reportes

| Metodo | Ruta | Descripcion | Rol |
|---|---|---|---|
| `GET` | `/reportes/ventas` | Ventas por periodo, categoria, producto | `admin` |
| `GET` | `/reportes/stock-bajo` | Productos bajo stock minimo | `admin`, `almacen` |
| `GET` | `/reportes/cuadre-caja` | Cuadre por turno y fecha | `admin` |
| `GET` | `/reportes/puntos` | Resumen de puntos acumulados/canjeados | `admin` |

### Parametros comunes de reportes

```
?fecha_desde=2026-06-01
&fecha_hasta=2026-06-08
&id_categoria=3
&agrupar_por=producto
```

## Logs de auditoria

| Metodo | Ruta | Descripcion | Rol |
|---|---|---|---|
| `GET` | `/logs` | Listar logs (filtros: usuario, modulo, fecha) | `admin` |

```json
// GET /logs?modulo=ventas&fecha_desde=2026-06-01
[
  {
    "id_log": 1,
    "id_usuario": 1,
    "modulo": "ventas",
    "accion": "CREAR_VENTA",
    "detalle": "Venta #42 — Total: S/ 150.00",
    "ip_origen": "192.168.1.5",
    "fecha": "2026-06-08T10:30:00"
  }
]
```

## Archivos a crear

| Archivo | Contenido |
|---|---|
| `backend/app/schemas/caja.py` | TurnoCreate, TurnoResponse, MovimientoCajaResponse |
| `backend/app/schemas/puntos.py` | CanjeRequest, MovimientoPuntosResponse |
| `backend/app/schemas/promociones.py` | PromocionCreate, PromocionResponse |
| `backend/app/schemas/reportes.py` | ReporteVentas, ReporteStock, CuadreCaja |
| `backend/app/services/caja_service.py` | Logica apertura/cierre/cuadre |
| `backend/app/services/puntos_service.py` | Calculo, acumulacion, canje, expiracion |
| `backend/app/services/reportes_service.py` | Consultas agregadas |
| `backend/app/services/logs_service.py` | Registro y consulta de auditoria |
| `backend/app/api/v1/caja.py` | Router caja y turnos |
| `backend/app/api/v1/puntos.py` | Router puntos y promociones |
| `backend/app/api/v1/reportes.py` | Router reportes |
| `backend/app/api/v1/logs.py` | Router logs |
