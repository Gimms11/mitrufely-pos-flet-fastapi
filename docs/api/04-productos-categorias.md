# 04 — Productos y Categorias

**Base productos:** `/api/v1/productos`
**Base categorias:** `/api/v1/categorias`
**Roles:** `admin`, `almacen`

---

## Categorias

### `GET /categorias`

Lista todas las categorias.

**Response 200:**
```json
[
  {
    "id_categoria": 1,
    "nombre": "Tortas",
    "descripcion": "Tortas y pasteles frescos"
  }
]
```

### `GET /categorias/{id}`

Obtiene una categoria por ID.

### `POST /categorias`

Crea una categoria.

**Request:**
```json
{
  "nombre": "Postres",
  "descripcion": "Postres individuales"
}
```

### `PUT /categorias/{id}`

Actualiza una categoria.

### `DELETE /categorias/{id}`

Elimina logicamente una categoria (soft delete: `is_deleted = true`).

**Regla:** Solo se puede eliminar si no tiene productos **activos** (`estado = true`). Si los productos asociados estan inactivos, se permite la eliminacion.

| Status | Detail |
|---|---|
| `400` | No se puede eliminar: categoria tiene productos activos asociados |

---

## Productos

### `GET /productos`

Lista productos con paginacion y filtros.

**Query params:** `?id_categoria=1&q=torta&pagina=1&limite=20&incluir_inactivos=false`

**Response 200:**
```json
{
  "items": [
    {
      "id_producto": 1,
      "id_categoria": 1,
      "categoria": "Tortas",
      "nombre": "Torta de Chocolate",
      "descripcion": "Torta de chocolate belga con relleno de fresa",
      "precio": 45.00,
      "stock_actual": 12,
      "stock_minimo": 5,
      "imagen_url": null,
      "estado": true
    }
  ],
  "total": 1,
  "pagina": 1,
  "limite": 20
}
```

### `GET /productos/{id}`

Obtiene un producto por ID.

### `POST /productos`

Crea un producto.

**Request:**
```json
{
  "id_categoria": 1,
  "nombre": "Torta de Vainilla",
  "descripcion": "Torta de vainilla con crema",
  "precio": 40.00,
  "stock_minimo": 5,
  "imagen_url": null
}
```

### `PUT /productos/{id}`

Actualiza un producto.

### `DELETE /productos/{id}`

Desactiva un producto (soft delete: `estado = false`).

**Cascada:** Todos los lotes asociados al producto se marcan automaticamente con `is_deleted = true` para mantener la consistencia del inventario.

### `GET /productos/stock-bajo`

Productos con stock actual <= stock minimo.

**Response 200:**
```json
[
  {
    "id_producto": 3,
    "nombre": "Cupcake de Vainilla",
    "stock_actual": 2,
    "stock_minimo": 10,
    "categoria": "Postres"
  }
]
```
