# 06 — Ventas POS

**Base:** `/api/v1/ventas`
**Roles:** `admin`, `cajero`

---

## `POST /ventas`

Crea una venta completa. **Transaccion atomica.**

**Request:**
```json
{
  "id_cliente": 1,
  "tipo_entrega": "TIENDA",
  "detalles": [
    {
      "id_producto": 1,
      "cantidad": 2,
      "precio_unitario": 45.00
    },
    {
      "id_producto": 5,
      "cantidad": 1,
      "precio_unitario": 15.00
    }
  ],
  "metodos_pago": [
    {
      "tipo_pago": "EFECTIVO",
      "monto": 60.00
    },
    {
      "tipo_pago": "YAPE",
      "monto": 45.00
    }
  ],
  "tipo_documento": "BOLETA",
  "usar_puntos": 0
}
```

**Response 201:**
```json
{
  "id_venta": 42,
  "id_cliente": 1,
  "cliente": "ALBERT MIJAEL GARAYAR MUNIVE",
  "id_usuario_cajero": 2,
  "cajero": "Juan Cajero",
  "tipo_entrega": "TIENDA",
  "estado": "PAGADO",
  "estado_pago": "PAGADO",
  "subtotal_productos": 105.00,
  "costo_envio": 0.00,
  "total_igv": 18.90,
  "total": 123.90,
  "puntos_ganados": 6,
  "puntos_utilizados": 0,
  "fecha_venta": "2026-06-08T10:30:00",
  "detalles": [
    {
      "id_detalle": 100,
      "id_producto": 1,
      "producto": "Torta de Chocolate",
      "cantidad": 2,
      "precio_unitario": 45.00,
      "subtotal": 90.00
    },
    {
      "id_detalle": 101,
      "id_producto": 5,
      "producto": "Cupcake de Vainilla",
      "cantidad": 1,
      "precio_unitario": 15.00,
      "subtotal": 15.00
    }
  ],
  "metodos_pago": [
    {
      "id_pago": 80,
      "tipo_pago": "EFECTIVO",
      "monto": 60.00
    },
    {
      "id_pago": 81,
      "tipo_pago": "YAPE",
      "monto": 45.00,
      "numero_operacion": "912345678"
    }
  ],
  "documento": {
    "id_documento": 42,
    "tipo_documento": "BOLETA",
    "numero_serie": "B001",
    "numero_correlativo": "00000042",
    "receptor_numero": "72720455",
    "receptor_nombre": "ALBERT MIJAEL GARAYAR MUNIVE"
  }
}
```

**Que sucede en la transaccion:**
1. Valida turno de caja abierto (con lock `FOR UPDATE`)
2. Valida cliente (con lock `FOR UPDATE` para evitar lost-update en puntos)
3. Si `usar_puntos > 0`: descuenta puntos del cliente y calcula descuento
4. Valida stock de cada producto (lotes ACTIVOS, no vencidos, no eliminados)
5. Crea `venta` + `detalles_venta` (ordenados por `id_producto` para evitar deadlocks)
6. Descuenta lotes por FEFO (First Expired First Out) con lock `FOR UPDATE`
7. Solo lotes con `fecha_vencimiento > now()` son elegibles
8. Crea `metodos_pago`
9. Descuenta `producto.stock_actual`
10. Registra `kardex_inventario` (VENTA) por cada lote consumido
11. Si BOLETA + DNI: acumula puntos sobre el total **antes del descuento** por canje
12. Registra `movimientos_puntos` (CANJE si aplica)
13. Genera `documento` con correlativo unico (lock sobre serie)
14. Registra `historial_estados_venta`
15. Registra `movimientos_caja` (INGRESO)
16. Registra `logs_sistema` (CREAR_VENTA)
17. Si algo falla en cualquier paso → **rollback total**

| Status | Detail |
|---|---|
| `400` | Stock insuficiente para producto X (disponible: 2) |
| `400` | No hay turno de caja abierto |
| `400` | Cliente no encontrado |
| `400` | Suma de pagos no cubre el total |
| `400` | Cliente sin puntos disponibles |
| `400` | Puntos insuficientes. Disponibles: X |
| `400` | Sistema de recompensas no configurado |

> **Nota:** `puntos_ganados` se calcula sobre `subtotal_productos + total_igv` (antes del descuento por canje de puntos). Ej: subtotal S/ 100 + IGV S/ 18 = base S/ 118 → 5.9 → 5 puntos ganados.

---

## `GET /ventas`

Lista ventas con filtros.

**Query params:** `?fecha_desde=2026-06-01&fecha_hasta=2026-06-08&estado=PAGADO&id_cajero=2&pagina=1&limite=20`

**Response 200:**
```json
{
  "items": [
    {
      "id_venta": 42,
      "id_cliente": 1,
      "cliente": "ALBERT MIJAEL GARAYAR MUNIVE",
      "id_usuario_cajero": 2,
      "cajero": "Juan Cajero",
      "estado": "PAGADO",
      "estado_pago": "PAGADO",
      "total": 123.90,
      "puntos_ganados": 6,
      "fecha_venta": "2026-06-08T10:30:00"
    }
  ],
  "total": 1,
  "pagina": 1,
  "limite": 20
}
```

---

## `GET /ventas/{id}`

Obtiene una venta con todo su detalle (mismo schema que `POST` response).

---

## `PUT /ventas/{id}/anular`

Anula una venta. Revierte stock, puntos y kardex.

**Request:**
```json
{
  "justificacion": "Cliente cancelo el pedido"
}
```

**Efectos:**
- `venta.estado = ANULADO` y `venta.estado_pago = PENDIENTE`
- Bloquea la venta con `FOR UPDATE` (previene doble anulacion)
- Revierte stock en `productos` y `lotes` (restaura cada lote consumido via kardex)
- Si el lote estaba AGOTADO y no ha vencido, se reactiva a ACTIVO
- Registra reverso en `kardex_inventario` (AJUSTE) por cada lote restaurado
- Revierte puntos acumulados (`venta.puntos_ganados`)
- Devuelve puntos canjeados (`venta.puntos_utilizados`)
- Si el admin tiene turno abierto: registra `movimientos_caja` (EGRESO)
- Registra en `historial_estados_venta`
- Registra en `logs_sistema` (ANULAR_VENTA)

| Status | Detail |
|---|---|
| `400` | Solo se pueden anular ventas en estado PAGADO |
| `403` | Solo admin puede anular ventas |

---

## `GET /ventas/{id}/pagos`

Lista los pagos de una venta.

**Response 200:**
```json
[
  {
    "id_pago": 80,
    "tipo_pago": "EFECTIVO",
    "monto": 60.00
  },
  {
    "id_pago": 81,
    "tipo_pago": "YAPE",
    "monto": 45.00,
    "numero_operacion": "912345678"
  }
]
```

---

## `GET /documentos/venta/{id_venta}`

Obtiene el comprobante de una venta.

**Response 200:**
```json
{
  "id_documento": 42,
  "id_venta": 42,
  "tipo_documento": "BOLETA",
  "numero_serie": "B001",
  "numero_correlativo": "00000042",
  "receptor_numero": "72720455",
  "receptor_nombre": "ALBERT MIJAEL GARAYAR MUNIVE",
  "receptor_direccion": "Av. Principal 123",
  "fecha_generacion": "2026-06-08T10:30:00"
}
```
