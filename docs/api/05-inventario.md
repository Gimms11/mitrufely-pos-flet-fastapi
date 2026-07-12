# 05 — Inventario (Lotes y Kardex)

**Base lotes:** `/api/v1/lotes`
**Base kardex:** `/api/v1/kardex`
**Roles:** `admin`, `almacen`

---

## Lotes

### `GET /lotes`

Lista lotes con filtros.

**Query params:** `?id_producto=1&estado=ACTIVO&proximos_vencer=true`

**Response 200:**
```json
[
  {
    "id_lote": 1,
    "id_producto": 1,
    "producto": "Torta de Chocolate",
    "fecha_ingreso": "2026-06-01T08:00:00",
    "fecha_vencimiento": "2026-06-15T00:00:00",
    "cantidad_inicial": 20,
    "stock_actual": 12,
    "estado": "ACTIVO"
  }
]
```

### `GET /lotes/{id}`

Obtiene un lote por ID.

### `POST /lotes`

Registra ingreso de un nuevo lote. Incrementa `stock_actual` del producto.

**Request:**
```json
{
  "id_producto": 1,
  "fecha_ingreso": "2026-06-08T08:00:00",
  "fecha_vencimiento": "2026-06-20T00:00:00",
  "cantidad_inicial": 30
}
```

**Response 201:** (schema del lote creado)

**Efectos:**
- Crea lote con `stock_actual = cantidad_inicial`
- Incrementa `producto.stock_actual += cantidad_inicial`
- Registra entrada en `kardex_inventario` (tipo `INGRESO`)

| Status | Detail |
|---|---|
| `404` | Producto no encontrado |

### `PUT /lotes/{id}`

Actualiza datos de un lote existente. Solo modifica metadatos (fechas y estado), no altera el stock ni `cantidad_inicial`.

**Request:**
```json
{
  "fecha_vencimiento": "2026-07-01T00:00:00",
  "estado": "VENCIDO"
}
```

| Campo | Tipo | Descripcion |
|---|---|---|
| `fecha_ingreso` | datetime | Corregir fecha de ingreso |
| `fecha_vencimiento` | datetime | Extender o corregir vencimiento |
| `estado` | string | `ACTIVO`, `AGOTADO`, `VENCIDO` |

**Response 200:** (schema del lote actualizado)

| Status | Detail |
|---|---|
| `404` | Lote no encontrado |
| `400` | Estado invalido (debe ser ACTIVO, AGOTADO o VENCIDO) |

### `DELETE /lotes/{id}`

Elimina logicamente un lote (soft delete: `is_deleted = true`).

**Efectos:**
- `lote.is_deleted = True`
- `producto.stock_actual -= lote.stock_actual` (devuelve el stock al estado anterior)
- `lote.stock_actual = 0`
- Registra entrada en `kardex_inventario` tipo `MERMA` con cantidad negativa y justificacion `"Eliminacion de lote #ID"`

**Response 200:** (schema del lote eliminado)

| Status | Detail |
|---|---|
| `404` | Lote no encontrado |

### `GET /lotes/proximos-vencer`

Lotes activos con fecha de vencimiento dentro de los proximos N dias (default 7).

**Query params:** `?dias=7`

---

## Kardex

**Base:** `/api/v1/kardex`
**Roles:** `admin`, `almacen`

El kardex es un registro **append-only** (nunca se modifica ni elimina) que audita todos los movimientos de inventario. Los lotes son la fuente de verdad del stock; el kardex es la traza de auditoría.

### Tipos de movimiento

| Tipo | Cuándo se genera |
|---|---|
| `INGRESO` | Al crear un lote (`POST /lotes`). Cantidad positiva. |
| `VENTA` | Al registrar una venta. Cantidad negativa. (Fase 4) |
| `MERMA` | Al eliminar un lote (`DELETE /lotes`). Cantidad negativa. |
| `AJUSTE` | Al hacer un ajuste manual de inventario o anular una venta. Puede ser positivo o negativo. |

### `GET /kardex`

Historial de movimientos de inventario.

**Query params:** `?id_producto=1&tipo=INGRESO&fecha_desde=2026-06-01&fecha_hasta=2026-06-08`

**Response 200:**
```json
[
  {
    "id_movimiento": 1,
    "id_producto": 1,
    "producto": "Torta de Chocolate",
    "id_lote": 1,
    "id_detalle": null,
    "id_usuario": 1,
    "usuario": "Admin Sistema",
    "tipo_movimiento": "INGRESO",
    "cantidad": 20,
    "justificacion": "Ingreso de lote #1",
    "fecha_movimiento": "2026-06-01T08:30:00"
  }
]
```

### `GET /kardex/producto/{id}`

Historial de movimientos de un producto especifico.

**Response 200:** (mismo schema que `GET /kardex`, filtrado por producto)
