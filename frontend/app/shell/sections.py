"""Section registry. Maps Section key -> (label, icon, group, roles).
Replaces the if/elif dispatch chain in the old DashboardView."""
import flet as ft

# Section keys
DASHBOARD = "Dashboard"
POS = "POS"
PRODUCTOS = "Productos"
CATEGORIAS = "Categorias"
CLIENTES = "Clientes"
INVENTARIO = "Inventario"
CAJA = "Caja"
PUNTOS = "Puntos"
REPORTES = "Reportes"
USUARIOS = "Usuarios"
LOGS = "Logs"

# (key, label, icon, group, roles)
SECTIONS = [
    (DASHBOARD,  "Dashboard",   ft.Icons.DASHBOARD,              "Operaciones", {"admin","cajero","almacen"}),
    (POS,        "POS",         ft.Icons.POINT_OF_SALE,          "Operaciones", {"admin","cajero"}),
    (CAJA,       "Caja",        ft.Icons.ACCOUNT_BALANCE_WALLET, "Operaciones", {"admin","cajero"}),
    (PRODUCTOS,  "Productos",   ft.Icons.INVENTORY,              "Inventario",  {"admin","almacen"}),
    (CATEGORIAS, "Categorías",  ft.Icons.CATEGORY,               "Inventario",  {"admin","almacen"}),
    (INVENTARIO, "Inventario",  ft.Icons.WAREHOUSE,              "Inventario",  {"admin","almacen"}),
    (CLIENTES,   "Clientes",    ft.Icons.PEOPLE,                 "Gestión",     {"admin","cajero"}),
    (PUNTOS,     "Puntos",      ft.Icons.CARD_GIFTCARD,          "Gestión",     {"admin"}),
    (REPORTES,   "Reportes",    ft.Icons.BAR_CHART,              "Gestión",     {"admin"}),
    (USUARIOS,   "Usuarios",    ft.Icons.MANAGE_ACCOUNTS,        "Sistema",     {"admin"}),
    (LOGS,       "Logs",        ft.Icons.RECEIPT_LONG,           "Sistema",     {"admin"}),
]

SECTION_GROUPS = ["Operaciones", "Inventario", "Gestión", "Sistema"]


def sections_for_role(role: str):
    role = (role or "cajero").lower()
    return [(k, l, i, g) for (k, l, i, g, roles) in SECTIONS if role in roles]


def build_section_view(section: str, page, on_logout=None, on_navigate=None):
    """Factory: returns the ft.Control for a section. Preserves each view's
    public facade (XView(page, ...).build())."""
    if section == DASHBOARD:
        from app.views.dashboard import DashboardView
        return DashboardView(page, on_logout=on_logout, on_navigate=on_navigate).build()
    if section == POS:
        from app.views.pos import POSView
        return POSView(page).build()
    if section == CAJA:
        from app.views.caja import CajaView
        return CajaView(page).build()
    if section == PRODUCTOS:
        from app.views.productos import ProductosView
        return ProductosView(page).build()
    if section == CATEGORIAS:
        from app.views.categorias import CategoriasView
        return CategoriasView(page).build()
    if section == CLIENTES:
        from app.views.clientes import ClientesView
        return ClientesView(page).build()
    if section == INVENTARIO:
        from app.views.inventario import InventarioView
        return InventarioView(page).build()
    if section == PUNTOS:
        from app.views.puntos import PuntosView
        return PuntosView(page).build()
    if section == REPORTES:
        from app.views.reportes import ReportesView
        return ReportesView(page).build()
    if section == USUARIOS:
        from app.views.usuarios import UsuariosView
        return UsuariosView(page).build()
    if section == LOGS:
        from app.views.logs import LogsView
        return LogsView(page).build()
    # Fallback
    from app.views.dashboard import DashboardView
    return DashboardView(page, on_logout=on_logout, on_navigate=on_navigate).build()
