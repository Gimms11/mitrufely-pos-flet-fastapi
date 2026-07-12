# Fases de Implementacion — MitrufelyPOS

| Fase | Contenido | Estado |
|---|---|---|
| [Fase 0 — Scaffolding](00-scaffolding.md) | Docker, estructura, modelos, Alembic, seed, scripts | Completada |
| [Fase 1 — Autenticacion](01-autenticacion.md) | JWT, bcrypt, roles, login/me, dependencias | Completada |
| [Fase 2 — Backend CRUDs](02-backend-cruds.md) | Clientes, productos, categorias, lotes, usuarios | Completada |
| [Fase 2.5 — Kardex](02.5-kardex.md) | Registro append-only de movimientos de inventario | Completada |
| [Fase 3 — Integracion Consulta DNI/RUC](03-consulta-peru.md) | Servicio HTTP para DNI/RUC via API externa json.pe | Completada |
| [Fase 4 — Ventas POS](04-ventas-pos.md) | Transaccion atomica, pagos, comprobantes, kardex | Completada |
| [Fase 5 — Caja, Puntos y Reportes](05-caja-puntos-reportes.md) | Apertura/cierre, fidelizacion, reportes, logs | Completada |
| [Fase 6 — Frontend Flet](06-frontend.md) | Vistas completas, integracion con todos los endpoints | Pendiente |

## Registros de cambios

| Fase | CHANGELOG |
|------|-----------|
| Fase 4 | [CHANGELOG_FASE4.md](CHANGELOG_FASE4.md) — Correcciones post-auditoria, FEFO, locks |
| Fase 5 | [CHANGELOG_FASE5.md](CHANGELOG_FASE5.md) — Caja, puntos, reportes, migraciones |

## Como leer cada fase

Cada documento de fase contiene:

- **Objetivo:** que se construye en esa fase
- **Endpoints implementados:** rutas nuevas expuestas por el backend
- **Modelos usados:** tablas de BD involucradas
- **Servicios nuevos:** logica de negocio creada en `backend/app/services/`
- **Schemas nuevos:** schemas Pydantic creados en `backend/app/schemas/`
- **Dependencias con fases anteriores:** que necesita estar listo antes
