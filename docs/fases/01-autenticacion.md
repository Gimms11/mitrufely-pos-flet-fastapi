# Fase 1 — Autenticacion y Seguridad

**Estado:** Completada
**Depende de:** Fase 0

## Objetivo

Implementar el sistema de autenticacion con JWT, hashing de contraseñas con bcrypt, control de acceso por roles (RBAC), y dependencias reutilizables de autorizacion.

## Endpoints implementados

### `POST /api/v1/auth/login`

Autentica al usuario y retorna un token JWT.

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
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "user_id": 1,
  "nombre": "Admin Sistema",
  "rol": "admin"
}
```

**Errores:**
- `401` — Credenciales invalidas
- `401` — Usuario inactivo

### `GET /api/v1/auth/me`

Retorna los datos del usuario autenticado (requiere header `Authorization: Bearer <token>`).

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

**Errores:**
- `401` — Token invalido o expirado
- `401` — Usuario no encontrado o inactivo

## Componentes de seguridad

| Componente | Ubicacion | Funcion |
|---|---|---|
| `hash_password` | `core/security.py` | Hashea con bcrypt |
| `verify_password` | `core/security.py` | Verifica contra hash |
| `create_access_token` | `core/security.py` | Genera JWT con expiracion (480 min default) |
| `decode_access_token` | `core/security.py` | Decodifica y valida JWT |
| `get_current_user` | `core/dependencies.py` | Extrae usuario desde Bearer token |
| `require_role(*roles)` | `core/dependencies.py` | Factory de dependencia por roles |

## Esquema RBAC

| Rol | Permisos |
|---|---|
| `admin` | Acceso total |
| `cajero` | POS, ventas, clientes (lectura/creacion), caja (solo su turno) |
| `almacen` | Productos, categorias, lotes, kardex, inventario |

## Archivos creados/modificados

| Archivo | Cambio |
|---|---|
| `backend/app/api/v1/auth.py` | Router con schemas inline y endpoints login/me |
| `backend/app/api/router.py` | Incluye router auth |
| `backend/app/core/security.py` | JWT + bcrypt completo |
| `backend/app/core/dependencies.py` | get_current_user + require_role |
| `backend/app/core/exceptions.py` | AuthError, ForbiddenError |
| `backend/app/core/error_handlers.py` | Handler global AppError |
| `backend/app/main.py` | CORS, lifespan, prefijo /api/v1 |
