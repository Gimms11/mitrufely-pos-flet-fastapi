import logging
import flet as ft
from app.stores.app_state import app_state
from app.services.api_client import api_client
from app.views.login import LoginView
from app.views.dashboard import DashboardView
from app.design_system import build_theme, FONT_FILES

logging.basicConfig(level=logging.INFO)


class MitrufelyApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self._setup_page()
        self._show_view()

    def _setup_page(self):
        self.page.title = "MitrufelyPOS"
        self.page.window.width = 1280
        self.page.window.height = 800
        self.page.window.min_width = 1024
        self.page.window.min_height = 600
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.fonts = FONT_FILES
        self.page.theme = build_theme()
        self.page.padding = 0
        self.page.on_resized = self._on_resize
        api_client.on_unauthorized = self._on_logout

    def _show_view(self):
        self.page.clean()
        if app_state.is_authenticated:
            self._show_dashboard()
        else:
            self._show_login()
        self.page.update()

    def _show_login(self):
        login_view = LoginView(self.page, on_login_success=self._on_login_success)
        self.page.add(login_view.build())

    def _show_dashboard(self):
        dashboard_view = DashboardView(self.page, on_logout=self._on_logout)
        self.page.add(dashboard_view.build())

    def _on_login_success(self):
        self._show_view()

    def _on_logout(self):
        try:
            if self.page.dialog:
                self.page.close(self.page.dialog)
        except Exception:
            pass
        try:
            for overlay in list(self.page.overlay):
                self.page.overlay.remove(overlay)
        except Exception:
            pass
        app_state.clear()
        api_client.logout()
        self._show_view()

    def _on_resize(self, e):
        self.page.update()


def main(page: ft.Page):
    MitrufelyApp(page)


if __name__ == "__main__":
    ft.app(target=main, assets_dir="assets")
