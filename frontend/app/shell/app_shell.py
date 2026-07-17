"""AppShell: the authenticated layout. Sidebar + topbar + animated content host."""
import flet as ft
from app.design_system import CREAM, SP_6, MOTION_NORMAL
from app.shell.sidebar import Sidebar
from app.shell.topbar import Topbar
from app.shell.sections import build_section_view, CAJA
from app.stores.app_state import app_state


class AppShell:
    def __init__(self, page: ft.Page, on_logout=None):
        self.page = page
        self.on_logout = on_logout
        self.sidebar = None
        self.topbar = None
        self.switcher = None

    def build(self):
        self.sidebar = Sidebar(page=self.page, on_navigate=self._navigate, on_logout=self.on_logout)
        self.topbar = Topbar(page=self.page, on_turn_click=lambda e: self._navigate(CAJA))
        initial = build_section_view(app_state.current_section, self.page, on_logout=self.on_logout, on_navigate=self._navigate)
        self.switcher = ft.AnimatedSwitcher(
            ft.Container(content=initial, expand=True, padding=SP_6, bgcolor=CREAM),
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=MOTION_NORMAL, reverse_duration=MOTION_NORMAL,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
        )
        # kick off turno check (mirrors old DashboardView._check_turno_actual)
        self.page.run_task(self._check_turno_actual)
        return ft.Row(
            [
                self.sidebar,
                ft.Column(
                    [self.topbar, ft.Container(expand=True, content=self.switcher)],
                    expand=True, spacing=0,
                ),
            ],
            expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    def _navigate(self, section: str):
        app_state.current_section = section
        # Rebuild content (sidebar refreshes its own highlight; topbar updates title in place)
        new_view = build_section_view(section, self.page, on_logout=self.on_logout, on_navigate=self._navigate)
        self.switcher.content = ft.Container(content=new_view, expand=True, padding=SP_6, bgcolor=CREAM)
        self.topbar.set_title(section)
        self.sidebar.refresh_highlight()
        try:
            self.page.update()
        except Exception:
            pass

    async def _check_turno_actual(self):
        from app.services.api_client import api_client
        try:
            res = await api_client.get("/caja/turno-actual")
            app_state.turno_abierto = True
            app_state.turno_id = res.get("id_turno")
        except Exception:
            app_state.turno_abierto = False
            app_state.turno_id = None
        
        try:
            if hasattr(self.page, "topbar") and self.page.topbar:
                self.page.topbar.refresh_turno_status()
        except Exception:
            pass
