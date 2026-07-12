# Fase 6 — Frontend Flet

**Estado:** Implementado (todas las vistas funcionales)
**Depende de:** Fase 0, Fase 1, Fase 2, Fase 3, Fase 4, Fase 5

> **Stack:** Flet 0.25.2 + httpx. App de escritorio (Windows) con ventana
> 1280×800, theme LIGHT y sidebar adaptativo por rol.
> Consume el backend en `http://localhost:8010/api/v1` (variable
> `FRONTEND_API_URL`) y la consulta de DNI/RUC pasa por el backend, que a su
> vez usa la API externa [json.pe](https://docs.json.pe/) (Fase 3).

---

## Dashboard — Diseño inteligente con endpoints existentes

El dashboard se construye **sin un endpoint dedicado**. El frontend compone 5 llamadas en paralelo al iniciar y las refresca cada 60 segundos.

```
Al abrir dashboard:
  ├── GET /caja/turno-actual                    ← caja_service, sin filtros
  ├── GET /reportes/ventas?agrupar_por=dia&fecha_desde=HOY&fecha_hasta=HOY
  ├── GET /reportes/ventas?agrupar_por=producto&fecha_desde=HOY&fecha_hasta=HOY
  ├── GET /productos/stock-bajo                 ← producto_service
  ├── GET /lotes/proximos-vencer?dias=7          ← lote_service
  └── GET /reportes/puntos                      ← reportes_service
```

### Layout del dashboard

```
┌──────────────────────────────────────────────────────────┐
│  MITRUFELY POS                          👤 Admin Sistema │
├──────────┬───────────────────────────────────────────────┤
│ Sidebar  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌──────┐│
│          │  │Ventas   │ │Caja     │ │Stock    │ │Puntos││
│ 📊 Dash  │  │Hoy      │ │Turno    │ │Bajo     │ │Activos│
│ 🛒 POS   │  │S/1,580  │ │S/1,780  │ │3 prod   │ │8,450 ││
│ 📦 Prod  │  │23 ventas│ │Esperado │ │⚠️        │ │pts   ││
│ 👥 Cli   │  └─────────┘ └─────────┘ └─────────┘ └──────┘│
│ 📁 Cat   │                                               │
│ 📋 Inv   │  ┌────────────────────┐ ┌──────────────────┐ │
│ 💰 Caja  │  │ Top Productos Hoy  │ │ Ventas por Hora  │ │
│ ⭐ Pts   │  │ 1. Torta Choc (12) │ │ 08 ████████  S/420│ │
│ 📈 Rep   │  │ 2. Cupcake Vain (8)│ │ 09 ██████████ S/520│ │
│          │  │ 3. Cheesecake  (5) │ │ 10 ██████    S/310│ │
│          │  │ 4. Pie Limón   (3) │ │ 11 █████     S/230│ │
│          │  │ 5. Brownie     (2) │ │ 12 ████      S/100│ │
│          │  └────────────────────┘ └──────────────────┘ │
│          │                                               │
│          │  ┌──────────────────────────────────────────┐ │
│          │  │ ⚠️ Alertas                              │ │
│          │  │ • Torta Chocolate: stock 2 (mín 5)      │ │
│          │  │ • Cupcake Vainilla: stock 1 (mín 10)    │ │
│          │  │ • Lote #14 vence 2026-06-11 (3 días)    │ │
│          │  │ • Lote #18 vence 2026-06-13 (5 días)    │ │
│          │  └──────────────────────────────────────────┘ │
└──────────┴───────────────────────────────────────────────┘
```

### Mapeo endpoint → Widget (pseudocódigo Flet)

```python
class DashboardView:
    async def did_mount(self):
        hoy = date.today().isoformat()

        # 5 llamadas en paralelo
        turno, ventas_dia, top_prod, stock_bajo, lotes_vencer, puntos = await asyncio.gather(
            api.get("/caja/turno-actual"),                                          # → Widget Caja
            api.get(f"/reportes/ventas?agrupar_por=dia&fecha_desde={hoy}&fecha_hasta={hoy}"),  # → Widget Ventas Hoy
            api.get(f"/reportes/ventas?agrupar_por=producto&fecha_desde={hoy}&fecha_hasta={hoy}"), # → Top 5
            api.get("/productos/stock-bajo"),                                       # → Widget Stock Bajo
            api.get("/lotes/proximos-vencer?dias=7"),                               # → Widget Lotes por Vencer
            api.get("/reportes/puntos"),                                            # → Widget Puntos
        )
        self._renderizar(ventas_dia, turno, top_prod, stock_bajo, lotes_vencer, puntos)
```

### Widget 1: Ventas Hoy (tarjeta valor + cantidad)

**Fuente:** `GET /reportes/ventas?agrupar_por=dia&fecha_desde=HOY&fecha_hasta=HOY`

```
Response → [{"cantidad_vendida": 32, "total_ventas": 1580.50, "ventas_count": 23}]
```

Muestra: `S/ 1,580.50` grande, `23 ventas` chico abajo. Si array vacío → `S/ 0.00`.

### Widget 2: Caja Actual (tarjeta estado turno)

**Fuente:** `GET /caja/turno-actual`

```
Si turno abierto → "Turno abierto — Saldo esperado: S/ 1,780.00"
Si null → "Sin turno abierto — Abrir caja para vender"
```

Color de fondo: verde si abierto, gris si cerrado.

### Widget 3: Stock Bajo (tarjeta contador + alerta)

**Fuente:** `GET /productos/stock-bajo`

```
Response → [{"id_producto": 3, "nombre": "Torta Chocolate", "stock_actual": 2, "stock_minimo": 5}, ...]
```

Muestra: `3 productos bajo mínimo`. Si > 0, mostrar badge rojo + lista abajo en sección Alertas.

### Widget 4: Puntos Activos (tarjeta valor total)

**Fuente:** `GET /reportes/puntos`

```
Response → {"saldo_actual_total": 8450, "clientes_con_puntos": 42, ...}
```

Muestra: `8,450 pts en circulación` + `42 clientes`.

### Widget 5: Top Productos Hoy (tabla ranking)

**Fuente:** `GET /reportes/ventas?agrupar_por=producto&fecha_desde=HOY&fecha_hasta=HOY`

```
Response → [{"producto": "Torta Chocolate", "cantidad_vendida": 12, "total_ventas": 540.00}, ...]
```

Ordenar por `cantidad_vendida` descendente, mostrar top 5. Si array vacío → "Sin ventas hoy".

### Widget 6: Ventas por Hora (gráfico de barras simple)

**Fuente:** `GET /ventas/?fecha_desde=HOY&fecha_hasta=HOY`

```
Response → items con "fecha_venta": "2026-06-08T08:30:00", "total": 59.00
```

Procesar localmente: agrupar por `fecha_venta.hour`, sumar `total` por hora.  
Renderizar como barras horizontales con `flet.Container` de ancho proporcional.

### Widget 7: Alertas combinadas (lista unificada)

Compone dos fuentes:

| Fuente | Qué aporta |
|--------|-----------|
| `GET /productos/stock-bajo` | Productos con `stock_actual < stock_minimo` |
| `GET /lotes/proximos-vencer?dias=7` | Lotes activos que vencen en ≤7 días |

Unifica en una sola lista con íconos ⚠️, ordenada por urgencia (primero los que vencen mañana, luego stock más bajo).

---

## Refresco automático

```python
import asyncio

class DashboardView:
    async def _auto_refresh(self):
        while True:
            await asyncio.sleep(60)
            await self._cargar_datos()
```

Solo refresca los widgets de datos (1-7), no reconstruye la UI completa. Usa `self.widget.content = nuevo_contenido` + `self.update()`.

---

## Navegación desde el dashboard

Cada tarjeta/widget es cliqueable como atajo:

| Widget | Click → Navega a |
|--------|-----------------|
| Ventas Hoy | `views/reportes/` con filtro de hoy pre-seleccionado |
| Caja Actual | `views/caja/` (abrir/cerrar turno) |
| Stock Bajo | `views/productos/` con filtro `solo_stock_bajo=true` |
| Top Productos | `views/reportes/` con agrupación `producto` |
| Alertas (lote) | `views/inventario/` con filtro del lote específico |

---

## Vista Reportes — Extensión natural del dashboard

La vista de reportes (`views/reportes/`) es donde el dashboard se expande:

```
┌─ Selector de reporte ──────────────────────────┐
│ [Ventas ▼] [Caja ▼] [Puntos ▼] [Stock Bajo ▼] │
├─ Filtros ──────────────────────────────────────┤
│ Desde: [2026-06-01]  Hasta: [2026-06-08]       │
│ Agrupar: [Producto ▼]  Categoría: [Todas ▼]   │
├─ Resultados ───────────────────────────────────┤
│ ┌──────────────────────────────────────────┐   │
│ │ Producto         Cantidad   Total Vtas   │   │
│ │ Torta Chocolate      32      S/ 1,440    │   │
│ │ Cheesecake           18      S/ 720      │   │
│ │ ...                                      │   │
│ └──────────────────────────────────────────┘   │
└────────────────────────────────────────────────┘
```

Endpoints usados:
- `GET /reportes/ventas?agrupar_por=X&fecha_desde=Y&fecha_hasta=Z&id_categoria=W`
- `GET /reportes/cuadre-caja?fecha_desde=X&fecha_hasta=Z&id_usuario=W`
- `GET /reportes/puntos?fecha_desde=X&fecha_hasta=Z`
- `GET /reportes/stock-bajo`

---

## Vistas restantes (prioridad de implementación)

| # | Vista | Endpoints | Prioridad | Notas |
|---|-------|-----------|-----------|-------|
| 1 | **POS** | `GET /productos/`, `GET /clientes/buscar/`, `GET /clientes/consultar-dni/`, `POST /ventas` | Crítica | Vista principal. Sin esto no se puede vender. |
| 2 | **Caja** | `POST /caja/abrir`, `PUT /caja/cerrar`, `GET /caja/turno-actual`, `GET /caja/movimientos`, `POST /caja/movimientos` | Crítica | Sin turno abierto no hay ventas. Ya está implementada la lógica de negocio. |
| 3 | **Dashboard** | 5 endpoints (ver arriba) | Alta | Da visibilidad inmediata al negocio. |
| 4 | **Clientes** | `GET /clientes/`, `POST /clientes/`, `PUT /clientes/`, `GET /clientes/buscar/`, `GET /clientes/consultar-dni/` | Alta | Necesario para crear clientes en POS. |
| 5 | **Productos** | `GET /productos/`, `POST /productos/`, `PUT /productos/`, `DELETE /productos/` | Media | Administración de catálogo. |
| 6 | **Inventario** | `GET /lotes/`, `POST /lotes/`, `GET /kardex/`, `GET /lotes/proximos-vencer` | Media | Control de stock y vencimientos. |
| 7 | **Reportes** | `GET /reportes/ventas`, `GET /reportes/cuadre-caja`, `GET /reportes/puntos`, `GET /reportes/stock-bajo` | Media | Ya existe la lógica en backend. |
| 8 | **Categorías** | `GET /categorias/`, `POST /categorias/`, `PUT /categorias/`, `DELETE /categorias/` | Baja | CRUD simple, rápido de implementar. |
| 9 | **Puntos** | `GET /puntos/cliente/`, `POST /puntos/canjear`, `GET /config/recompensas`, `PUT /config/recompensas`, `GET /promociones/`, `POST /promociones/` | Baja | Fidelización. |

---

## Arquitectura del frontend

```
frontend/
├── main.py                    ← Entry point (MitrufelyApp)
└── app/
    ├── config.py              ← API_BASE_URL desde env (http://localhost:8010/api/v1)
    ├── theme.py               ← Paleta corporativa + constantes de estilo + card_shadow()
    ├── services/
    │   └── api_client.py      ← Cliente HTTP (httpx) con token JWT
    ├── stores/
    │   └── app_state.py       ← Estado global (token, user, turno)
    ├── views/                 ← Pantallas (una por modulo)
    │   ├── login.py           ← Login (email + password)
    │   ├── dashboard.py       ← Dashboard con KPIs en vivo + sidebar por rol
    │   ├── pos/               ← Terminal POS + historial de ventas
    │   ├── productos/         ← Catálogo CRUD
    │   ├── clientes/          ← Clientes CRUD + consulta DNI/RUC (json.pe)
    │   ├── categorias/        ← Categorías CRUD
    │   ├── inventario/        ← Lotes + Kardex
    │   ├── caja/              ← Turnos, movimientos, admin cajas
    │   ├── puntos/            ← Promociones, config recompensas, consulta puntos
    │   ├── reportes/          ← Ventas, stock, cuadre, puntos
    │   ├── usuarios/          ← Gestión de usuarios (admin)
    │   └── logs/              ← Logs del sistema (admin)
    └── widgets/
        └── notify.py          ← SnackBars unificados (notify / notify_by_color)
```

## Estado actual

| Componente | Estado |
|---|------|
| `main.py` | Completo (ventana 1280×800, theme LIGHT) |
| `config.py` | Completo (puerto 8010 por defecto) |
| `theme.py` | Completo (paleta verde/naranja + constantes auxiliares) |
| `api_client.py` | Completo (get/post/put/delete con token, manejo de 401) |
| `app_state.py` | Completo (token, user, turno) |
| `widgets/notify.py` | Completo (SnackBars transitorios unificados) |
| `login.py` | Completo (email + password + validación) |
| `dashboard.py` | Completo (sidebar por rol + widgets de datos en vivo) |
| `pos/`, `clientes/`, `productos/`, `categorias/`, `inventario/`, `caja/`, `puntos/`, `reportes/`, `usuarios/`, `logs/` | Todas implementadas y funcionales |

## Flujo de navegacion

```
Login → Dashboard
  ├── POS (cajero, admin)
  ├── Productos (almacen, admin)
  ├── Clientes (cajero, admin)
  ├── Categorias (almacen, admin)
  ├── Inventario (almacen, admin)
  ├── Caja (cajero, admin)
  ├── Puntos (admin)
  └── Reportes (admin)
```

El sidebar se adapta segun el rol del usuario autenticado.
