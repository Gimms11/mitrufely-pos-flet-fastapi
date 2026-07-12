# 09 — Reportes y Logs

**Base reportes:** `/api/v1/reportes`
**Base logs:** `/api/v1/logs`
**Roles:** `admin` (reportes, logs), `almacen` (solo stock bajo)

---

## Reportes

### `GET /reportes/ventas`

Ventas por periodo con agrupacion. Excluye ventas anuladas.

**Query params:** `?fecha_desde=2026-06-01&fecha_hasta=2026-06-08&id_categoria=1&agrupar_por=producto`

`agrupar_por`: `producto` (default), `categoria`, `dia`, `cajero`

| agrupar_por | Campo `producto` contiene | Orden |
|-------------|--------------------------|-------|
| `producto` | Nombre del producto | `total_ventas` descendente |
| `categoria` | Nombre de la categoria | `total_ventas` descendente |
| `dia` | Fecha (YYYY-MM-DD) | `total_ventas` descendente |
| `cajero` | ID del cajero | `total_ventas` descendente |

**Response 200:**
```json
[
  {
    "producto": "Torta de Chocolate",
    "categoria": "Tortas",
    "cantidad_vendida": 25,
    "total_ventas": 1125.00,
    "ventas_count": 15
  },
  {
    "producto": "Torta de Vainilla",
    "categoria": "Tortas",
    "cantidad_vendida": 18,
    "total_ventas": 720.00,
    "ventas_count": 10
  }
]
```

---

### `GET /reportes/stock-bajo`

Productos con stock por debajo del minimo.

**Response 200:**
```json
[
  {
    "id_producto": 3,
    "nombre": "Cupcake de Vainilla",
    "categoria": "Postres",
    "stock_actual": 2,
    "stock_minimo": 10,
    "deficit": -8,
    "precio": 15.00
  }
]
```

**Roles:** `admin`, `almacen`

---

### `GET /reportes/cuadre-caja`

Cuadre de caja por turno y fecha.

**Query params:** `?fecha_desde=2026-06-01&fecha_hasta=2026-06-08&id_usuario=2`

**Response 200:**
```json
[
  {
    "id_turno": 5,
    "caja": "Caja Principal",
    "usuario": "Juan Cajero",
    "fecha_apertura": "2026-06-08T08:00:00",
    "fecha_cierre": "2026-06-08T18:00:00",
    "saldo_inicial": 200.00,
    "total_ingresos": 1450.00,
    "total_egresos": 69.50,
    "saldo_esperado": 1580.50,
    "saldo_final_real": 1580.50,
    "diferencia": 0.00,
    "cantidad_ventas": 12
  }
]
```

---

### `GET /reportes/puntos`

Resumen de puntos acumulados y canjeados.

**Query params:** `?fecha_desde=2026-06-01&fecha_hasta=2026-06-08`

**Response 200:**
```json
{
  "puntos_acumulados": 450,
  "puntos_canjeados": 120,
  "puntos_expirados": 30,
  "saldo_actual_total": 300,
  "clientes_con_puntos": 25,
  "top_clientes": [
    {
      "id_cliente": 1,
      "cliente": "ALBERT MIJAEL GARAYAR MUNIVE",
      "puntos_actuales": 150,
      "total_acumulado_historico": 350
    }
  ]
}
```

---

## Logs de Auditoria

### `GET /logs`

Lista registros de auditoria del sistema.

**Query params:** `?id_usuario=1&modulo=ventas&accion=CREAR_VENTA&fecha_desde=2026-06-01&fecha_hasta=2026-06-08&pagina=1&limite=50`

**Response 200:**
```json
{
  "items": [
    {
      "id_log": 1,
      "id_usuario": 1,
      "usuario": "Admin Sistema",
      "modulo": "ventas",
      "accion": "CREAR_VENTA",
      "detalle": "Venta #42 — Total: S/ 123.90 — Cliente: 72720455",
      "ip_origen": "192.168.1.5",
      "fecha": "2026-06-08T10:30:00"
    },
    {
      "id_log": 2,
      "id_usuario": 2,
      "usuario": "Juan Cajero",
      "modulo": "caja",
      "accion": "ABRIR_TURNO",
      "detalle": "Turno #5 — Caja Principal — Saldo inicial: S/ 200.00",
      "ip_origen": "192.168.1.10",
      "fecha": "2026-06-08T08:00:00"
    }
  ],
  "total": 2,
  "pagina": 1,
  "limite": 50
}
```

**Acciones registradas automaticamente:**
- `LOGIN`, `LOGOUT`
- `CREAR_VENTA`, `ANULAR_VENTA`
- `ABRIR_TURNO`, `CERRAR_TURNO`
- `CREAR_USUARIO`, `EDITAR_USUARIO`, `DESACTIVAR_USUARIO`
- `INGRESO_LOTE`, `REGISTRAR_MERMA`
- `CANJEAR_PUNTOS`
- `CAMBIAR_CONFIGURACION`
