# CHANGELOG — Fase 4: Ventas POS

**Fecha:** 2026-06-08
**Estado:** Completado

---

## Cambios realizados

### Schemas nuevos
| Archivo | Contenido |
|---------|-----------|
| `backend/app/schemas/ventas.py` | `VentaCreate`, `DetalleVentaCreate`, `MetodoPagoCreate`, `VentaResponse`, `DetalleVentaResponse`, `MetodoPagoResponse`, `DocumentoMiniResponse`, `VentaItem`, `VentaListResponse`, `AnulacionVentaRequest`, `AnulacionVentaResponse` |
| `backend/app/schemas/documentos.py` | `DocumentoResponse` |

### Servicios nuevos
| Archivo | Funciones | Motivo |
|---------|-----------|--------|
| `backend/app/services/venta_service.py` | `crear_venta`, `obtener_venta_completa`, `listar_ventas`, `anular_venta`, `listar_pagos_venta` | Transacción atómica completa de venta con FEFO |
| `backend/app/services/documento_service.py` | `obtener_documento`, `obtener_documento_por_venta` | Consulta de comprobantes |

### Routers nuevos
| Archivo | Prefijo | Endpoints |
|---------|---------|-----------|
| `backend/app/api/v1/ventas.py` | `/api/v1/ventas` | `POST /`, `GET /`, `GET /{id}`, `PUT /{id}/anular`, `GET /{id}/pagos` |
| `backend/app/api/v1/documentos.py` | `/api/v1/documentos` | `GET /{id}`, `GET /venta/{id_venta}` |

### Archivos modificados
| Archivo | Cambio | Motivo |
|---------|--------|--------|
| `backend/app/api/router.py` | +2 `include_router` (ventas, documentos) | Registrar nuevos routers |

### Documentación actualizada
| Archivo | Cambio | Motivo |
|---------|--------|--------|
| `docs/fases/04-ventas-pos.md` | Estado → Completado; FIFO → FEFO | Corregir estrategia de despacho para productos perecibles |
| `docs/fases/README.md` | Fase 2, 3, 4 → Completada | Sincronizar con realidad del código |
| `docs/api/06-ventas.md` | FIFO → FEFO | Consistencia con la implementación |

---

## Reglas de negocio implementadas

1. **Transacción atómica:** Venta completa es all-or-nothing. Si cualquier paso falla → rollback total.
2. **FEFO (First Expired First Out):** Los lotes se descuentan ordenados por `fecha_vencimiento` ascendente.
3. **Consumo multi-lote:** Un producto puede abastecerse desde múltiples lotes en una misma venta.
4. **Validación de stock:** Se valida `SUM(stock_actual)` de lotes disponibles, no lote individual.
5. **Turno abierto obligatorio:** No se puede vender sin turno de caja abierto.
6. **Puntos por BOLETA + DNI:** Solo acumulan puntos las boletas con DNI del cliente. Facturas no acumulan.
7. **Canje de puntos en venta:** Descuento = `puntos * tasa_conversion`.
8. **Límite de billetera:** Puntos no superan `limite_puntos_billetera` de la configuración activa.
9. **Kardex por lote:** Cada lote consumido genera un registro kardex individual (`VENTA`).
10. **Anulación con reverso:** Anular venta revierte stock, registra kardex `AJUSTE`, revierte puntos.

## Estrategia de concurrencia

- `SELECT FOR UPDATE` en filas de lotes (FEFO) + fila de producto.
- `SELECT FOR UPDATE` en turno de caja durante validacion de venta.
- `SELECT FOR UPDATE` en filas de documentos por serie para evitar duplicados de correlativos.
- Previene sobreventa cuando multiples cajeros procesan ventas simultaneamente.
- Adquisicion de locks en orden deterministico (lotes por fecha_vencimiento ASC).

## Correcciones post-auditoria (2026-06-08)

- **C1:** Correlativos de documento ahora usan lock sobre la serie para evitar race condition.
- **C3:** Anulacion de venta ahora restaura lote.stock_actual desde registros kardex individuales.
- **A2:** _validar_turno_abierto ahora adquiere lock SELECT FOR UPDATE sobre el turno durante la venta.
- **A3:** Anulacion de venta ahora registra MovimientoCaja EGRESO en el turno abierto del admin.

## Compatibilidad

- **Hacia atrás:** 100% compatible. Cero cambios en modelos, migraciones o servicios existentes.
- **Hacia adelante:** Prepara `movimientos_caja` y `movimientos_puntos` para Fase 5.
- **Kardex:** Reutiliza `kardex_service.registrar_movimiento()` sin modificaciones.
- **Producto:** Reutiliza `producto_service.obtener_producto_con_lock()` sin modificaciones.
