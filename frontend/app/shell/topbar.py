"""Top bar: section title + turn status + date + user avatar."""
import datetime
import flet as ft
from app.design_system import BONE, BURGUNDY, INK, INK_500, OUTLINE_VARIANT, SP_4, SP_6
from app.shell.sections import SECTIONS
from app.stores.app_state import app_state
from app.components.turn_status import TurnStatusBadge


def _label_for(section):
    for (k, l, i, g, roles) in SECTIONS:
        if k == section:
            return l
    return section


class Topbar(ft.Container):
    def __init__(self, *, page, on_turn_click=None):
        self._page = page
        self._title = ft.Text(_label_for(app_state.current_section), font_family="Fraunces",
                              size=20, weight=ft.FontWeight.W_600, color=INK)
        initials = "".join([w[0] for w in (app_state.user_name or "U").split()][:2]).upper()
        avatar = ft.Container(
            content=ft.Text(initials, color=BONE, size=13, weight=ft.FontWeight.W_600),
            bgcolor=BURGUNDY, width=32, height=32, border_radius=16,
            alignment=ft.alignment.center,
        )
        today = datetime.date.today().strftime("%d/%m/%Y")
        self._turn_status = TurnStatusBadge(abierto=app_state.turno_abierto, turno_id=app_state.turno_id,
                                            on_click=lambda e: on_turn_click(e) if on_turn_click else None)
        right = ft.Row([
            self._turn_status,
            ft.Container(width=SP_4),
            ft.Row([ft.Icon(ft.Icons.CALENDAR_TODAY, size=16, color=INK_500),
                    ft.Text(today, size=12, color=INK_500)], spacing=4),
            ft.Container(width=SP_4),
            avatar,
            ft.Text(app_state.user_name or "", size=13, color=INK, weight=ft.FontWeight.W_500),
        ], spacing=0)
        super().__init__(
            content=ft.Row([self._title, ft.Container(expand=True), right],
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
            bgcolor=BONE, padding=ft.padding.symmetric(horizontal=SP_6, vertical=SP_4),
            border=ft.border.only(bottom=ft.border.BorderSide(1, OUTLINE_VARIANT)),
        )
        self._page.topbar = self

    def refresh_turno_status(self):
        self._turn_status.update_state(app_state.turno_abierto, app_state.turno_id)

    def set_title(self, section):
        """Update the title text after a section change (called by AppShell)."""
        self._title.value = _label_for(section)
        try: self._title.update()
        except Exception: pass
