"""Cash-turn status indicator for the topbar."""
import flet as ft
from app.ui.data import Badge


class TurnStatusBadge(ft.Container):
    """Abierto/Cerrado + turno id. Clickable to navigate to Caja."""
    def __init__(self, *, abierto, turno_id=None, on_click=None):
        self._on_click = on_click
        super().__init__(content=self._build_content(abierto, turno_id),
                         on_click=on_click, ink=True, padding=ft.padding.symmetric(horizontal=4, vertical=2))

    def _build_content(self, abierto, turno_id=None):
        if abierto:
            b = Badge(f"Turno #{turno_id} abierto", tone="success",
                      icon=ft.Icon(ft.Icons.LOCK_OPEN, size=12))
        else:
            b = Badge("Sin turno abierto", tone="warning",
                      icon=ft.Icon(ft.Icons.LOCK_OUTLINE, size=12))
        return ft.Row([b], alignment=ft.MainAxisAlignment.END)

    def update_state(self, abierto, turno_id=None):
        self.content = self._build_content(abierto, turno_id)
        try:
            self.update()
        except Exception:
            pass
