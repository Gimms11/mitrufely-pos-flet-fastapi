import flet as ft
from app.services.api_client import api_client, APIError
from app.stores.app_state import app_state
from app.theme import (
    PRIMARY,
    PRIMARY_DARK,
    BACKGROUND,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    ERROR,
)


class LoginView:
    def __init__(self, page: ft.Page, on_login_success):
        self.page = page
        self.on_login_success = on_login_success

    def build(self):
        self.email_field = ft.TextField(
            label="Email",
            width=320,
            prefix_icon=ft.Icons.EMAIL,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            on_change=self._clear_error,
            on_submit=self._on_submit,
        )
        self.password_field = ft.TextField(
            label="Contraseña",
            password=True,
            can_reveal_password=True,
            width=320,
            prefix_icon=ft.Icons.LOCK,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            on_change=self._clear_error,
            on_submit=self._on_submit,
        )
        self.error_text = ft.Text("", color=ERROR, size=13)
        self.login_btn = ft.ElevatedButton(
            "Iniciar Sesión",
            width=320,
            height=44,
            style=ft.ButtonStyle(
                bgcolor=PRIMARY,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=8),
            ),
            on_click=self._on_login,
        )
        self.loading_indicator = ft.ProgressBar(width=320, visible=False, color=PRIMARY)

        return ft.Container(
            expand=True,
            bgcolor=BACKGROUND,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.STORE, size=72, color=PRIMARY),
                    ft.Text(
                        "MitrufelyPOS",
                        size=34,
                        weight=ft.FontWeight.BOLD,
                        color=PRIMARY_DARK,
                    ),
                    ft.Text(
                        "Sistema de Ventas e Inventarios",
                        size=15,
                        color=TEXT_SECONDARY,
                    ),
                    ft.Divider(height=36, color=ft.Colors.TRANSPARENT),
                    ft.Container(
                        padding=ft.padding.all(32),
                        border_radius=12,
                        bgcolor=ft.Colors.WHITE,
                        shadow=ft.BoxShadow(
                            spread_radius=1,
                            blur_radius=15,
                            color=ft.Colors.with_opacity(0.1, ft.Colors.BLACK),
                        ),
                        content=ft.Column(
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            spacing=14,
                            controls=[
                                self.email_field,
                                self.password_field,
                                self.error_text,
                                self.loading_indicator,
                                ft.Container(height=6),
                                self.login_btn,
                            ],
                        ),
                    ),
                ],
            ),
        )

    def _set_loading(self, loading: bool):
        self.login_btn.disabled = loading
        self.email_field.disabled = loading
        self.password_field.disabled = loading
        self.loading_indicator.visible = loading
        self.login_btn.text = "Ingresando..." if loading else "Iniciar Sesión"
        self.page.update()

    async def _on_login(self, e):
        email = (self.email_field.value or "").strip()
        password = self.password_field.value

        if not email or not password:
            self.error_text.value = "Ingrese email y contraseña"
            self.page.update()
            return

        self.error_text.value = ""
        self._set_loading(True)

        try:
            data = await api_client.login(email, password)
            app_state.token = data["access_token"]
            app_state.user_id = data["user_id"]
            app_state.user_name = data["nombre"]
            app_state.user_role = data["rol"]
            self._set_loading(False)
            self.on_login_success()
        except APIError as ex:
            self._set_loading(False)
            self.error_text.value = ex.message
            self.page.update()
        except Exception as ex:
            import traceback
            traceback.print_exc()
            self._set_loading(False)
            self.error_text.value = f"Error de conexión: {ex}"
            self.page.update()

    async def _on_submit(self, e):
        await self._on_login(e)

    def _clear_error(self, e):
        if self.error_text.value:
            self.error_text.value = ""
            self.page.update()
