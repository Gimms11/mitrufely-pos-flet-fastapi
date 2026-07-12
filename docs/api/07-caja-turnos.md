# 07 — Caja y Turnos

**Base caja:** `/api/v1/caja`
**Roles:** `admin`, `cajero` (solo su turno)

---

## `POST /caja/abrir`

Abre un turno de caja.

**Request:**
```json
{
  "id_caja": 1,
  "saldo_inicial": 200.00
}
```

**Response 201:**
```json
{
  "id_turno": 5,
  "id_caja": 1,
  "caja": "Caja Principal",
  "id_usuario": 2,
  "usuario": "Juan Cajero",
  "fecha_apertura": "2026-06-08T08:00:00",
  "saldo_inicial": 200.00,
  "estado": "ABIERTO"
}
```

| Status | Detail |
|---|---|
| `400` | Ya tienes un turno abierto |
| `400` | La caja seleccionada no esta activa |
| `400` | La caja seleccionada ya tiene un turno abierto (otro usuario) |

---

## `PUT /caja/cerrar`

Cierra el turno activo del usuario. Realiza cuadre automatico.

**Request:**
```json
{
  "saldo_final_real": 1580.50
}
```

**Response 200:**
```json
{
  "id_turno": 5,
  "id_caja": 1,
  "caja": "Caja Principal",
  "id_usuario": 2,
  "fecha_apertura": "2026-06-08T08:00:00",
  "fecha_cierre": "2026-06-08T18:00:00",
  "saldo_inicial": 200.00,
  "total_ingresos": 1450.00,
  "total_egresos": 69.50,
  "saldo_esperado": 1580.50,
  "saldo_final_real": 1580.50,
  "diferencia": 0.00,
  "estado": "CERRADO"
}
```

| Status | Detail |
|---|---|
| `400` | No tienes un turno abierto |

---

## `GET /caja/turno-actual`

Obtiene el turno activo del usuario autenticado.

**Response 200:** (schema del turno activo)

| Status | Detail |
|---|---|
| `404` | No hay turno abierto |

---

## `GET /caja/turnos`

Historial de turnos (admin ve todos, cajero solo los suyos).

**Query params:** `?id_usuario=2&estado=CERRADO&fecha=2026-06-08`

---

## `GET /caja/movimientos`

Movimientos del turno actual (ingresos por ventas, egresos manuales).

**Response 200:**
```json
[
  {
    "id_movimiento_caja": 1,
    "id_turno": 5,
    "tipo": "INGRESO",
    "monto": 123.90,
    "descripcion": "Venta #42",
    "fecha": "2026-06-08T10:30:00"
  },
  {
    "id_movimiento_caja": 2,
    "id_turno": 5,
    "tipo": "EGRESO",
    "monto": 20.00,
    "descripcion": "Compra de insumos",
    "fecha": "2026-06-08T12:00:00"
  }
]
```

---

## `POST /caja/movimientos`

Registra un movimiento manual (ingreso o egreso).

**Request:**
```json
{
  "tipo": "EGRESO",
  "monto": 20.00,
  "descripcion": "Compra de insumos"
}
```

**Response 201:** (schema del movimiento creado)

| Status | Detail |
|---|---|
| `400` | No hay turno abierto |
| `400` | El monto del egreso supera el saldo disponible |
