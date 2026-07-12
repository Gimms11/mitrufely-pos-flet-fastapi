"""Cash-turn status indicator for the topbar."""
import flet as ft
from app.ui.data import Badge


class TurnStatusBadge(ft.Container):
    """Abierto/Cerrado + turno id. Clickable to navigate to Caja."""
    def __init__(self, *, abierto, turno_id=None, on_click=None):
        if abierto:
            b = Badge(f"Turno #{turno_id} abierto", tone="success",
                      icon=ft.Icon(ft.Icons.LOCK_OPEN, size=12))
        else:
            b = Badge("Sin turno abierto", tone="warning",
                      icon=ft.Icon(ft.Icons.LOCK_OUTLINE, size=12))
        super().__init__(content=ft.Row([b], alignment=ft.MainAxisAlignment.END),
                         on_click=on_click, ink=True, padding=ft.padding.symmetric(horizontal=4, vertical=2))
