# API Backend — Endpoints consumibles por el Frontend

**Base URL:** `http://localhost:8010/api/v1`
**Auth:** Bearer token JWT (header `Authorization: Bearer <token>`)
**Content-Type:** `application/json`

## Modulos

| # | Modulo | Endpoints |
|---|---|---|
| [01](01-auth.md) | Autenticacion | login, me |
| [02](02-usuarios.md) | Usuarios | CRUD (admin) |
| [03](03-clientes.md) | Clientes | CRUD + consulta DNI/RUC |
| [04](04-productos-categorias.md) | Productos y Categorias | CRUD + stock |
| [05](05-inventario.md) | Lotes y Kardex | Ingreso, control vencimiento, historial |
| [06](06-ventas.md) | Ventas POS | Transaccion atomica, pagos, comprobantes |
| [07](07-caja-turnos.md) | Caja y Turnos | Apertura, cierre, movimientos |
| [08](08-puntos-promociones.md) | Puntos y Promociones | Acumulacion, canje, configuracion |
| [09](09-reportes-logs.md) | Reportes y Logs | Ventas, stock, cuadre, auditoria |
| — | Configuracion | `/api/v1/config/recompensas` (GET/PUT, admin). Documentado en [08](08-puntos-promociones.md). |

## Como leer cada modulo

Cada archivo documenta:

- **Ruta base** del modulo
- **Endpoints** con metodo, ruta, request y response
- **Codigos de error** esperados
- **Roles** requeridos para cada endpoint

## Autenticacion

Todos los endpoints (excepto `POST /auth/login`) requieren el header:

```
Authorization: Bearer eyJhbGciOiJIUzI1NiIs...
```

## Formato de respuestas

### Exito (2xx)
```json
{
  "id": 1,
  "nombre": "..."
}
// o array [...]
```

### Error (4xx, 5xx)
```json
{
  "detail": "Mensaje descriptivo del error"
}
```
