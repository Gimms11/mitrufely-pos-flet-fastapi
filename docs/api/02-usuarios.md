# 02 — Usuarios

**Base:** `/api/v1/usuarios`
**Roles:** `admin`

## `GET /`

Lista todos los usuarios.

**Query params:** `?rol=admin&estado=true`

**Response 200:**
```json
[
  {
    "id_usuario": 1,
    "id_rol": 1,
    "rol": "admin",
    "nombres": "Admin",
    "apellidos": "Sistema",
    "email": "admin@mitrufely.pe",
    "telefono": null,
    "estado": true,
    "fecha_creacion": "2026-06-01T00:00:00",
    "ultimo_acceso": "2026-06-08T10:30:00"
  }
]
```

---

## `GET /{id}`

Obtiene un usuario por ID.

**Response 200:** (mismo schema que el item del array)

| Status | Detail |
|---|---|
| `404` | Usuario con identificador '99' no encontrado |

---

## `POST /`

Crea un nuevo usuario.

**Request:**
```json
{
  "id_rol": 2,
  "nombres": "Juan",
  "apellidos": "Perez Lopez",
  "email": "juan@mitrufely.pe",
  "password": "cajero123",
  "telefono": "999888777",
  "estado": true
}
```

**Response 201:** (mismo schema que GET /{id})

| Status | Detail |
|---|---|
| `400` | Email ya registrado |
| `400` | Rol no existe |

---

## `PUT /{id}`

Actualiza datos de un usuario.

**Request:**
```json
{
  "nombres": "Juan Carlos",
  "telefono": "999888777",
  "estado": true
}
```

**Response 200:** (schema actualizado)

---

## `DELETE /{id}`

Desactiva un usuario (soft delete: `estado = false`).

**Response 200:**
```json
{
  "detail": "Usuario desactivado"
}
```
