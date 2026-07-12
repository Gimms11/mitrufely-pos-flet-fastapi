# 08 — Puntos y Promociones

**Base puntos:** `/api/v1/puntos`
**Base promociones:** `/api/v1/promociones`
**Base config:** `/api/v1/config`

---

## Puntos

### `GET /puntos/cliente/{id_cliente}`

Saldo y movimientos de puntos de un cliente.

**Response 200:**
```json
{
  "id_cliente": 1,
  "cliente": "ALBERT MIJAEL GARAYAR MUNIVE",
  "puntos_actuales": 150,
  "movimientos": [
    {
      "id_movimiento_punto": 10,
      "tipo_movimiento": "ACUMULACION",
      "cantidad": 6,
      "saldo_puntos_resultante": 156,
      "id_venta": 42,
      "fecha_movimiento": "2026-06-08T10:30:00",
      "fecha_expiracion": "2027-06-08T10:30:00"
    },
    {
      "id_movimiento_punto": 11,
      "tipo_movimiento": "CANJE",
      "cantidad": -6,
      "saldo_puntos_resultante": 150,
      "id_venta": 43,
      "fecha_movimiento": "2026-06-08T14:00:00"
    }
  ]
}
```

---

### `POST /puntos/canjear`

Canjea puntos por descuento en una venta. Solo se puede canjear durante el proceso de venta.

**Request:**
```json
{
  "id_cliente": 1,
  "puntos_a_usar": 50
}
```

**Response 200:**
```json
{
  "puntos_usados": 50,
  "descuento_obtenido": 2.50,
  "puntos_restantes": 100
}
```

| Status | Detail |
|---|---|
| `400` | Puntos insuficientes |
| `400` | Cliente sin puntos disponibles |

---

## Promociones

### `GET /promociones`

Lista promociones. Por defecto solo activas.

**Roles:** `admin`, `cajero`, `almacen`

**Query params:** `?activas=true`

**Response 200:**
```json
[
  {
    "id_promocion": 1,
    "nombre": "2x1 en Cupcakes",
    "porcentaje_descuento": 50.00,
    "costo_puntos": 100,
    "fecha_inicio": "2026-06-01T00:00:00",
    "fecha_fin": "2026-06-30T23:59:59",
    "estado": true
  }
]
```

### `POST /promociones` (admin)

Crea una promocion.

**Request:**
```json
{
  "nombre": "Descuento Verano",
  "porcentaje_descuento": 15.00,
  "costo_puntos": 200,
  "fecha_inicio": "2026-06-01T00:00:00",
  "fecha_fin": "2026-06-30T23:59:59"
}
```

### `PUT /promociones/{id}` (admin)

Actualiza una promocion.

### `DELETE /promociones/{id}` (admin)

Desactiva una promocion.

---

## Configuracion de Recompensas

### `GET /config/recompensas` (admin)

Obtiene la configuracion activa del sistema de puntos.

**Response 200:**
```json
{
  "id_config": 1,
  "tasa_conversion": 0.05,
  "limite_puntos_billetera": 10000,
  "dias_expiracion": 365,
  "estado": true
}
```

**Significado de los parametros:**
- `tasa_conversion: 0.05` → 5% del total de la compra se convierte en puntos (S/ 100 = 5 puntos)
- `limite_puntos_billetera: 10000` → maximo de puntos acumulables
- `dias_expiracion: 365` → los puntos expiran al año de ser ganados

### `PUT /config/recompensas` (admin)

Actualiza la configuracion de recompensas.

**Request:**
```json
{
  "tasa_conversion": 0.05,
  "limite_puntos_billetera": 10000,
  "dias_expiracion": 365
}
```
