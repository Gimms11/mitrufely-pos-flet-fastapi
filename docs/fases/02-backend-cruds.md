# Fase 2 — Backend CRUDs

**Estado:** Completado
**Depende de:** Fase 0, Fase 1

## Objetivo

Implementar todos los endpoints CRUD del backend: usuarios, clientes, categorias, productos y lotes. Poblar `schemas/` con schemas Pydantic y `services/` con logica de negocio.

## Modulos a implementar

### Usuarios (CRUD — solo admin)

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/usuarios` | Listar usuarios |
| `GET` | `/usuarios/{id}` | Obtener usuario |
| `POST` | `/usuarios` | Crear usuario |
| `PUT` | `/usuarios/{id}` | Actualizar usuario |
| `DELETE` | `/usuarios/{id}` | Desactivar usuario |

### Clientes (CRUD)

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/clientes` | Listar clientes (paginado, busqueda) |
| `GET` | `/clientes/{id}` | Obtener cliente |
| `POST` | `/clientes` | Crear cliente manual |
| `PUT` | `/clientes/{id}` | Actualizar cliente |
| `GET` | `/clientes/buscar/{documento}` | Buscar por numero de documento |
| `DELETE` | `/clientes/{id}` | Soft-delete cliente (`is_deleted = true`) |

### Categorias (CRUD)

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/categorias` | Listar categorias |
| `GET` | `/categorias/{id}` | Obtener categoria |
| `POST` | `/categorias` | Crear categoria |
| `PUT` | `/categorias/{id}` | Actualizar categoria |
| `DELETE` | `/categorias/{id}` | Eliminar categoria |

### Productos (CRUD)

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/productos` | Listar productos (paginado, filtro por categoria) |
| `GET` | `/productos/{id}` | Obtener producto |
| `POST` | `/productos` | Crear producto |
| `PUT` | `/productos/{id}` | Actualizar producto |
| `DELETE` | `/productos/{id}` | Desactivar producto |

### Lotes (CRUD)

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/lotes` | Listar lotes (filtro por producto, estado) |
| `GET` | `/lotes/{id}` | Obtener lote |
| `POST` | `/lotes` | Registrar ingreso de lote |
| `PUT` | `/lotes/{id}` | Actualizar lote (fechas, estado) |
| `DELETE` | `/lotes/{id}` | Soft-delete lote (`is_deleted = true`) |
| `GET` | `/lotes/proximos-vencer` | Listar lotes proximos a vencer |

## Archivos a crear

| Archivo | Contenido |
|---|---|
| `backend/app/schemas/usuarios.py` | UsuarioCreate, UsuarioUpdate, UsuarioResponse |
| `backend/app/schemas/clientes.py` | ClienteCreate, ClienteUpdate, ClienteResponse |
| `backend/app/schemas/categorias.py` | CategoriaCreate, CategoriaUpdate, CategoriaResponse |
| `backend/app/schemas/productos.py` | ProductoCreate, ProductoUpdate, ProductoResponse |
| `backend/app/schemas/lotes.py` | LoteCreate, LoteUpdate, LoteResponse |
| `backend/app/services/usuario_service.py` | Logica CRUD usuarios |
| `backend/app/services/cliente_service.py` | Logica CRUD clientes |
| `backend/app/services/categoria_service.py` | Logica CRUD categorias |
| `backend/app/services/producto_service.py` | Logica CRUD productos |
| `backend/app/services/lote_service.py` | Logica CRUD lotes |
| `backend/app/api/v1/usuarios.py` | Router usuarios |
| `backend/app/api/v1/clientes.py` | Router clientes |
| `backend/app/api/v1/categorias.py` | Router categorias |
| `backend/app/api/v1/productos.py` | Router productos |
| `backend/app/api/v1/lotes.py` | Router lotes |

## Dependencias de autorizacion

| Endpoint | Rol requerido |
|---|---|
| `/usuarios` (todos) | `admin` |
| `/clientes` lectura | `admin`, `cajero`, `almacen` |
| `/clientes` escritura | `admin`, `cajero` |
| `/categorias` | `admin`, `almacen` |
| `/productos` | `admin`, `almacen` |
| `/lotes` | `admin`, `almacen` |

## Reglas de Soft Delete

Las eliminaciones son logicas — los registros se marcan con `is_deleted = true` sin borrar datos fisicamente.

| Entidad | Columna | DELETE endpoint | Efectos adicionales |
|---|---|---|---|
| Clientes | `clientes.is_deleted` | `DELETE /clientes/{id}` | Referencias historicas en ventas intactas |
| Categorias | `categorias.is_deleted` | `DELETE /categorias/{id}` | Bloqueado si tiene productos activos |
| Lotes | `lotes.is_deleted` | `DELETE /lotes/{id}` | Resta stock del producto + kardex MERMA |
| Productos | `productos.estado = false` | `DELETE /productos/{id}` | Cascada: todos sus lotes → `is_deleted = true` |

**Filtros:** Todos los `GET` y busquedas omiten registros con `is_deleted = true` por defecto.

**Migración:** `alembic/versions/ca4392cdd77b_add_soft_delete_rules.py` — agrega columnas `is_deleted` a `clientes`, `categorias`, `lotes`.
