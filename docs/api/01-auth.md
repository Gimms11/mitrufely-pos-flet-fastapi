# 01 — Auth

**Base:** `/api/v1/auth`

## `POST /login`

Inicia sesion y obtiene token JWT.

**Auth:** No requerida

**Request:**
```json
{
  "email": "admin@mitrufely.pe",
  "password": "admin123"
}
```

**Response 200:**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user_id": 1,
  "nombre": "Admin Sistema",
  "rol": "admin"
}
```

| Status | Detail |
|---|---|
| `401` | Credenciales invalidas |
| `401` | Usuario inactivo. Contacte al administrador. |

---

## `GET /me`

Obtiene los datos del usuario autenticado.

**Auth:** Bearer token requerido

**Response 200:**
```json
{
  "id_usuario": 1,
  "nombres": "Admin",
  "apellidos": "Sistema",
  "email": "admin@mitrufely.pe",
  "rol": "admin"
}
```

| Status | Detail |
|---|---|
| `401` | Token invalido o expirado |
| `401` | Usuario no encontrado o inactivo |
