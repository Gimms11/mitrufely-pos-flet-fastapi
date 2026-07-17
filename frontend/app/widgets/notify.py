"""Notificaciones transitorias (SnackBars) unificadas para toda la app.

API moderna de Flet 0.25.x: se usa `page.open(ft.SnackBar(...))` en lugar del
`AlertDialog` modal que se duplicaba en cada vista. Mas liviano y consistente.

Uso tipico desde una vista:

    from app.widgets.notify import notify
    notify(self.page, "Venta completada", "success")
    notify(self.page, "Error de conexion", "error")

Para no tener que reescribir las ~60 llamadas existentes a `_show_toast`,
cada vista delega en `notify` mapeando su argumento `color` (las constantes
de `app.design_system`) al `kind` equivalente.
"""

import flet as ft
from app.design_system import (BURGUNDY as PRIMARY, ERROR, WARNING, SUCCESS,
                               BURGUNDY as INFO, INK as ON_SURFACE)


# Mapa color (constante de design_system) -> kind normalizado.
# Permite que las vistas sigan pasando SUCCESS/ERROR/WARNING/PRIMARY.
_COLOR_TO_KIND = {
    SUCCESS: "success",
    ERROR: "error",
    WARNING: "warning",
    PRIMARY: "info",
    INFO: "info",
}

# Mapa kind -> color de fondo del SnackBar.
_KIND_BG = {
    "success": SUCCESS,
    "error": ERROR,
    "warning": WARNING,
    "info": PRIMARY,
}


def notify(page: ft.Page, message: str, kind: str = "info"):
    """Muestra un SnackBar transitorio con el mensaje y color segun `kind`.

    `kind`: 'success' | 'error' | 'warning' | 'info'. Cualquier otro valor
    se trata como 'info'.
    """
    bg = _KIND_BG.get(kind, PRIMARY)
    snack = ft.SnackBar(
        content=ft.Text(message, color=ON_SURFACE if bg in (WARNING,) else ft.Colors.WHITE),
        bgcolor=bg,
        behavior=ft.SnackBarBehavior.FLOATING,
        duration=3500,
    )
    page.open(snack)


def notify_by_color(page: ft.Page, message: str, color: str):
    """Compatibilidad con la antigua firma `_show_toast(text, color)`.

    Acepta directamente las constantes de `app.design_system` (SUCCESS, ERROR, ...)
    y las traduce al kind correspondiente. Pensado para que cada vista delegue
    su `_show_toast` en una sola linea sin tocar sus llamadas internas.
    """
    notify(page, message, _COLOR_TO_KIND.get(color, "info"))
