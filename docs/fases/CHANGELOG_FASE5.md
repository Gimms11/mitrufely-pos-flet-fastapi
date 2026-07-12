# CHANGELOG — Fase 5: Caja, Puntos y Reportes

**Fecha:** 2026-06-08
**Estado:** Completado
**Depende de:** Fase 0, Fase 1, Fase 4

---

## Cambios realizados

### Modelos modificados
| Archivo | Cambio | Motivo |
|---------|--------|--------|
| `backend/app/models/movimientos_caja.py` | +`fecha` (DateTime, default=utcnow) | API requiere timestamp en cada movimiento de caja |

### Schemas nuevos
| Archivo | Contenido |
|---------|-----------|
| `backend/app/schemas/caja.py` | `TurnoAbrirRequest`, `TurnoCerrarRequest`, `TurnoResponse`, `MovimientoCajaCreate`, `MovimientoCajaResponse`, `TurnoListResponse` |
| `backend/app/schemas/puntos.py` | `CanjeRequest`, `CanjeResponse`, `MovimientoPuntosResponse`, `ClientePuntosResponse` |
| `backend/app/schemas/promociones.py` | `PromocionCreate`, `PromocionUpdate`, `PromocionResponse` |
| `backend/app/schemas/recompensas.py` | `ConfigRecompensasUpdate`, `ConfigRecompensasResponse` |
| `backend/app/schemas/reportes.py` | `ReporteVentasItem`, `ReporteStockBajoItem`, `CuadreCajaItem`, `TopClientePuntos`, `ReportePuntosResponse` |
| `backend/app/schemas/logs.py` | `LogResponse`, `LogListResponse` |

### Servicios nuevos
| Archivo | Funciones | Motivo |
|---------|-----------|--------|
| `backend/app/services/caja_service.py` | `abrir_turno`, `cerrar_turno`, `obtener_turno_actual`, `obtener_turno`, `listar_turnos`, `listar_movimientos_turno`, `registrar_movimiento_manual`, `_enriquecer_turno` | Control de caja con turnos, cuadre automático |
| `backend/app/services/puntos_service.py` | `obtener_puntos_cliente`, `canjear_puntos`, `obtener_config_recompensas`, `actualizar_config_recompensas` | Fidelización y recompensas |
| `backend/app/services/promocion_service.py` | `listar_promociones`, `obtener_promocion`, `crear_promocion`, `actualizar_promocion`, `desactivar_promocion` | CRUD de promociones |
| `backend/app/services/reportes_service.py` | `reporte_ventas`, `reporte_stock_bajo`, `reporte_cuadre_caja`, `reporte_puntos` | Reportes agregados |
| `backend/app/services/logs_service.py` | `listar_logs` | Consulta de auditoría |

### Routers nuevos
| Archivo | Prefijo | Endpoints |
|---------|---------|-----------|
| `backend/app/api/v1/caja.py` | `/api/v1/caja` | `POST /abrir`, `PUT /cerrar`, `GET /turno-actual`, `GET /turnos`, `GET /movimientos`, `POST /movimientos` |
| `backend/app/api/v1/puntos.py` | `/api/v1/puntos` | `GET /cliente/{id_cliente}`, `POST /canjear` |
| `backend/app/api/v1/promociones.py` | `/api/v1/promociones` | `GET /`, `POST /`, `PUT /{id}`, `DELETE /{id}` |
| `backend/app/api/v1/reportes.py` | `/api/v1/reportes` | `GET /ventas`, `GET /stock-bajo`, `GET /cuadre-caja`, `GET /puntos` |
| `backend/app/api/v1/logs.py` | `/api/v1/logs` | `GET /` |
| `backend/app/api/v1/config.py` | `/api/v1/config` | `GET /recompensas`, `PUT /recompensas` |

### Archivos modificados
| Archivo | Cambio | Motivo |
|---------|--------|--------|
| `backend/app/api/router.py` | +6 `include_router` (caja, puntos, promociones, reportes, logs, config) | Registrar nuevos routers |

### Documentación actualizada
| Archivo | Cambio | Motivo |
|---------|--------|--------|
| `docs/fases/05-caja-puntos-reportes.md` | Estado → Completado | Sincronizar con implementación |
| `docs/fases/README.md` | Fase 5 → Completada | Sincronizar con implementación |

---

## Reglas de negocio implementadas

### Caja
1. Solo un turno abierto por usuario. Error si se intenta abrir otro.
2. Cierre con cuadre: `saldo_esperado = saldo_inicial + total_ingresos - total_egresos`.
3. `diferencia = saldo_final_real - saldo_esperado`.
4. Egreso manual validado contra saldo disponible del turno.
5. Cajero solo ve sus propios turnos. Admin ve todos.
6. Logs de auditoría en apertura, cierre y cambios de configuración.

### Puntos
1. Canje: `descuento = puntos * tasa_conversion`.
2. Canje independiente de venta (también puede canjearse dentro de una venta vía Fase 4).
3. Historial completo de movimientos por cliente (acumulación, canje, ajuste, expiración, reverso).
4. Configuración de recompensas: tasa, límite de billetera, días de expiración.

### Promociones
1. CRUD completo con soft-disable (campo `estado`).
2. Listado con filtro `activas=true` por defecto.

### Reportes
1. `ventas`: agrupación por producto, categoría, día o cajero. Filtros: fechas, categoría.
2. `stock-bajo`: reutiliza `producto_service.listar_stock_bajo()`.
3. `cuadre-caja`: totales por turno con cantidad de ventas. Filtros: fechas, usuario.
4. `puntos`: resumen acumulados/canjeados/expirados, saldo total, top 5 clientes.

### Logs
1. Consulta paginada con filtros: usuario, módulo, acción, fechas.
2. Acciones registradas automáticamente por venta_service (CREAR_VENTA, ANULAR_VENTA), caja_service (ABRIR_TURNO, CERRAR_TURNO), puntos_service (CAMBIAR_CONFIGURACION).

## Compatibilidad

- **Hacia atrás:** Compatible. `venta_service.py` ya registra `MovimientoCaja` y `MovimientoPuntos` desde Fase 4. Los servicios de Fase 5 leen esos registros existentes.
- **Hacia adelante:** Preparado para Fase 6 (Frontend Flet). Todos los endpoints documentados están operativos.
- **Modelo MovimientoCaja:** Se añadió columna `fecha` (con default). Requiere recrear/actualizar BD si ya tiene datos.

## Impacto en migraciones

- El modelo `MovimientoCaja` ahora tiene una columna `fecha` (DateTime, nullable=False, default=datetime.utcnow).
- Se requiere generar una migracion Alembic (`alembic revision --autogenerate -m "add_fecha_to_movimientos_caja"`).

## Correcciones post-auditoria (2026-06-08)

- **A1:** Abrir turno ahora valida que la caja no tenga un turno abierto por otro usuario.
- **M2:** listar_turnos optimizado con batch aggregation (2 queries total en vez de 2N+1).
- **C2:** reporte_ventas reescrito con queries separadas por tipo de agrupacion (producto, categoria, dia, cajero).
- **M1:** reporte_cuadre_caja optimizado con batch aggregation (4 queries total en vez de 3N+1).
- **B1:** Import sin uso removido de promocion_service.py.
