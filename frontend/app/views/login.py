import flet as ft
from app.services.api_client import api_client, APIError
from app.stores.app_state import app_state
from app.design_system import (
    BURGUNDY,
    ORANGE,
    BONE,
    INK,
    INK_500,
    ERROR,
    SP_8,
    SP_4,
    anim,
    MOTION_SLOW,
)
from app.ui.inputs import FormField
from app.ui.buttons import PrimaryButton


class LoginView:
    def __init__(self, page: ft.Page, on_login_success):
        self.page = page
        self.on_login_success = on_login_success

    def build(self):
        self.email_field = FormField(
            "Email",
            prefix_icon=ft.Icons.EMAIL,
            on_change=self._clear_error,
            on_submit=self._on_submit,
        )
        self.password_field = FormField(
            "Contraseña",
            password=True,
            can_reveal=True,
            prefix_icon=ft.Icons.LOCK,
            on_change=self._clear_error,
            on_submit=self._on_submit,
        )
        self.error_text = ft.Text("", color=ERROR, size=13)
        self.loading_indicator = ft.ProgressBar(visible=False, color=BURGUNDY)
        self.login_btn = PrimaryButton(
            "Iniciar Sesión",
            on_click=self._on_login,
            full_width=True,
            size="lg",
        )

        # --- Brand panel (left) ---
        brand_panel = ft.Container(
            expand=True,
            bgcolor=BURGUNDY,
            padding=SP_8,
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Text(
                        "Mitrufely",
                        font_family="Fraunces",
                        size=48,
                        weight=ft.FontWeight.W_700,
                        color=BONE,
                    ),
                    ft.Container(
                        width=60,
                        height=4,
                        bgcolor=ORANGE,
                        border_radius=2,
                        margin=ft.margin.only(top=4, bottom=SP_4),
                    ),
                    ft.Text(
                        "Sistema POS artesanal para panaderías y pastelerías",
                        font_family="Inter",
                        size=15,
                        color=BONE,
                        opacity=0.85,
                        max_lines=2,
                    ),
                ],
            ),
        )

        # --- Form panel (right) ---
        header = ft.Column(
            spacing=2,
            controls=[
                ft.Text(
                    "Bienvenido",
                    font_family="Fraunces",
                    size=28,
                    weight=ft.FontWeight.W_600,
                    color=INK,
                ),
                ft.Text(
                    "Inicia sesión para continuar",
                    size=13,
                    color=INK_500,
                ),
            ],
        )

        form_panel = ft.Container(
            width=480,
            bgcolor=BONE,
            padding=SP_8,
            animate=anim(MOTION_SLOW),
            content=ft.Column(
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                spacing=14,
                controls=[
                    header,
                    self.email_field,
                    self.password_field,
                    self.error_text,
                    self.loading_indicator,
                    ft.Row([self.login_btn]),
                ],
            ),
        )

        return ft.Row(
            [brand_panel, form_panel],
            expand=True,
            spacing=0,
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
