import flet as ft
from app.services.api_client import api_client, APIError
from app.theme import (
    PRIMARY,
    PRIMARY_DARK,
    BACKGROUND,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
    SUCCESS,
    ERROR,
    WARNING,
    SURFACE,
)

class UsuariosView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.usuarios = []
        self.editing_id = None
        # Static role mappings based on database seed
        self.roles_map = {
            "1": "admin",
            "2": "cajero",
            "3": "almacen"
        }
        self.roles_reverse_map = {
            "admin": "1",
            "cajero": "2",
            "almacen": "3"
        }

    def build(self):
        self.new_btn = ft.ElevatedButton(
            "Nuevo Usuario",
            icon=ft.Icons.PERSON_ADD,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=self._open_create_modal,
        )

        self.table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=50,
            expand=True,
        )

        # Main Layout
        self.view_column = ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(
                                    "Gestión de Usuarios",
                                    size=24,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXT_PRIMARY,
                                ),
                                ft.Text(
                                    "Administre los accesos, contraseñas y roles del personal.",
                                    size=14,
                                    color=TEXT_SECONDARY,
                                ),
                            ],
                            spacing=4,
                        ),
                        self.new_btn,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=15),
                ft.Container(
                    content=self.table_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=10,
                    shadow=ft.BoxShadow(
                        spread_radius=1,
                        blur_radius=10,
                        color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
                    ),
                ),
            ],
            expand=True,
            spacing=0,
        )

        self.page.run_task(self._load_usuarios)

        return self.view_column

    async def _load_usuarios(self):
        self.table_container.content = ft.ProgressRing(color=PRIMARY)
        self.table_container.alignment = ft.alignment.center
        self.page.update()

        try:
            self.usuarios = await api_client.get("/usuarios/")

            if not self.usuarios:
                self.table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.PEOPLE_OUTLINE, size=48, color=TEXT_SECONDARY),
                        ft.Text("No se encontraron usuarios.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for u in self.usuarios:
                    estado_text = "Activo" if u.get("estado", True) else "Inactivo"
                    estado_color = SUCCESS if u.get("estado", True) else TEXT_SECONDARY

                    def make_edit_handler(usr):
                        return lambda e: self.page.run_task(self._open_edit_modal, usr)

                    def make_deactivate_handler(usr):
                        return lambda e: self.page.run_task(self._toggle_user_status, usr)

                    action_icon = ft.Icons.HIGHLIGHT_OFF if u.get("estado", True) else ft.Icons.PLAY_CIRCLE_OUTLINE
                    action_tooltip = "Desactivar" if u.get("estado", True) else "Activar"
                    action_color = ERROR if u.get("estado", True) else SUCCESS

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(str(u.get("id_usuario", "")))),
                                ft.DataCell(ft.Text(f"{u.get('nombres', '')} {u.get('apellidos', '')}")),
                                ft.DataCell(ft.Text(u.get("email", ""))),
                                ft.DataCell(ft.Text(u.get("rol", "").upper(), weight=ft.FontWeight.W_600)),
                                ft.DataCell(ft.Text(u.get("telefono") or "-")),
                                ft.DataCell(ft.Text(estado_text, color=estado_color, weight=ft.FontWeight.W_600)),
                                ft.DataCell(
                                    ft.Row(
                                        [
                                            ft.IconButton(
                                                ft.Icons.EDIT,
                                                icon_color=PRIMARY,
                                                on_click=make_edit_handler(u),
                                                tooltip="Editar",
                                            ),
                                            ft.IconButton(
                                                action_icon,
                                                icon_color=action_color,
                                                on_click=make_deactivate_handler(u),
                                                tooltip=action_tooltip,
                                            ),
                                        ],
                                        spacing=0,
                                    )
                                ),
                            ]
                        )
                    )

                self.table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=[
                                        ft.DataColumn(ft.Text("ID")),
                                        ft.DataColumn(ft.Text("Nombres")),
                                        ft.DataColumn(ft.Text("Email")),
                                        ft.DataColumn(ft.Text("Rol")),
                                        ft.DataColumn(ft.Text("Teléfono")),
                                        ft.DataColumn(ft.Text("Estado")),
                                        ft.DataColumn(ft.Text("Acciones")),
                                    ],
                                    rows=rows,
                                )
                            ],
                            scroll=ft.ScrollMode.AUTO,
                        )
                    ],
                    expand=True,
                )
                self.table_container.alignment = ft.alignment.top_left

        except Exception as ex:
            self.table_container.content = ft.Column(
                [
                    ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=ERROR),
                    ft.Text(f"Error al cargar usuarios: {str(ex)}", color=ERROR),
                    ft.ElevatedButton("Reintentar", on_click=lambda e: self.page.run_task(self._load_usuarios)),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )

        self.page.update()

    async def _open_create_modal(self, e):
        self.editing_id = None
        await self._show_user_dialog(None)

    async def _open_edit_modal(self, usr):
        self.editing_id = usr["id_usuario"]
        await self._show_user_dialog(usr)

    async def _show_user_dialog(self, data):
        is_edit = data is not None

        self.dlg_nombres = ft.TextField(
            label="Nombres",
            value=data.get("nombres", "") if is_edit else "",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_apellidos = ft.TextField(
            label="Apellidos",
            value=data.get("apellidos", "") if is_edit else "",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_email = ft.TextField(
            label="Email",
            value=data.get("email", "") if is_edit else "",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_password = ft.TextField(
            label="Contraseña" + (" (Dejar en blanco para no cambiar)" if is_edit else ""),
            password=True,
            can_reveal_password=True,
            value="",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_rol = ft.Dropdown(
            label="Rol",
            value=self.roles_reverse_map.get(data.get("rol", "cajero")) if is_edit else "2",
            options=[
                ft.dropdown.Option("1", "Administrador (admin)"),
                ft.dropdown.Option("2", "Cajero (cajero)"),
                ft.dropdown.Option("3", "Almacenero (almacen)"),
            ],
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_tel = ft.TextField(
            label="Teléfono",
            value=data.get("telefono", "") if is_edit and data.get("telefono") else "",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_estado = ft.Switch(
            label="Usuario Activo",
            value=data.get("estado", True) if is_edit else True,
        )

        self.dlg_error_text = ft.Text("", color=ERROR, size=13)
        self.dlg_cancel_btn = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(self.dialog))
        self.dlg_save_btn = ft.ElevatedButton(
            "Guardar",
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._save_user),
        )

        self.dialog = ft.AlertDialog(
            title=ft.Text("Editar Usuario" if is_edit else "Nuevo Usuario"),
            content=ft.Column(
                [
                    ft.Row([self.dlg_nombres, self.dlg_apellidos]),
                    ft.Row([self.dlg_email]),
                    ft.Row([self.dlg_password]),
                    ft.Row([self.dlg_rol, self.dlg_tel]),
                    ft.Row([self.dlg_estado]),
                    self.dlg_error_text,
                ],
                spacing=10,
                height=350,
                width=500,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                self.dlg_cancel_btn,
                self.dlg_save_btn,
            ],
        )

        self.page.open(self.dialog)

    async def _save_user(self, e=None):
        from app.widgets.forms import (
            validate_required, validate_email, mark_field_error, clear_field, mark_field_ok,
        )

        # Limpiar errores visuales previos
        self.dlg_error_text.value = ""
        for f in (self.dlg_nombres, self.dlg_apellidos, self.dlg_email, self.dlg_password):
            clear_field(f, self.dlg_error_text)
        self.page.update()

        nombres, err = validate_required(self.dlg_nombres.value, "Nombres")
        if err:
            mark_field_error(self.dlg_nombres, err, self.dlg_error_text)
            return

        apellidos, err = validate_required(self.dlg_apellidos.value, "Apellidos")
        if err:
            mark_field_error(self.dlg_apellidos, err, self.dlg_error_text)
            return

        email, err_email = validate_email(self.dlg_email.value)
        if err_email or not email:
            # Si esta vacio, tambien es obligatorio
            if not (self.dlg_email.value or "").strip():
                mark_field_error(self.dlg_email, "El email es obligatorio.", self.dlg_error_text)
            else:
                mark_field_error(self.dlg_email, err_email, self.dlg_error_text)
            return

        password = self.dlg_password.value
        rol_id = self.dlg_rol.value
        telefono = (self.dlg_tel.value or "").strip() or None
        estado = self.dlg_estado.value

        if not self.editing_id and not (password or "").strip():
            mark_field_error(self.dlg_password, "La contrasena es requerida para nuevos usuarios.", self.dlg_error_text)
            return

        # Marcar OK
        for f in (self.dlg_nombres, self.dlg_apellidos, self.dlg_email):
            mark_field_ok(f)

        payload = {
            "id_rol": int(rol_id),
            "nombres": nombres,
            "apellidos": apellidos,
            "email": email,
            "telefono": telefono,
            "estado": estado,
        }
        if (password or "").strip():
            payload["password"] = password.strip()

        self.dlg_save_btn.disabled = True
        self.dlg_cancel_btn.disabled = True
        self.page.update()

        try:
            if self.editing_id:
                await api_client.put(f"/usuarios/{self.editing_id}", json=payload)
            else:
                await api_client.post("/usuarios/", json=payload)

            self.page.close(self.dialog)
            await self._load_usuarios()
        except APIError as ex:
            self.dlg_error_text.value = ex.message
            self.dlg_save_btn.disabled = False
            self.dlg_cancel_btn.disabled = False
            self.page.update()
        except Exception as ex:
            self.dlg_error_text.value = f"Error al guardar: {str(ex)}"
            self.dlg_save_btn.disabled = False
            self.dlg_cancel_btn.disabled = False
            self.page.update()

    async def _toggle_user_status(self, usr):
        id_usr = usr["id_usuario"]
        nuevo_estado = not usr.get("estado", True)
        
        # Validar en el frontend para evitar llamadas innecesarias si es el único activo
        usuarios_activos = [u for u in self.usuarios if u.get("estado", True)]
        if not nuevo_estado and len(usuarios_activos) <= 1:
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text("No se puede desactivar al único usuario activo del sistema."),
                bgcolor=ERROR,
            )
            self.page.snack_bar.open = True
            await self._load_usuarios()
            return

        self.table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()
        try:
            await api_client.put(f"/usuarios/{id_usr}", json={"estado": nuevo_estado})
            await self._load_usuarios()
        except APIError as ex:
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(ex.message),
                bgcolor=ERROR,
            )
            self.page.snack_bar.open = True
            await self._load_usuarios()
        except Exception as ex:
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(f"Error al cambiar estado: {str(ex)}"),
                bgcolor=ERROR,
            )
            self.page.snack_bar.open = True
            await self._load_usuarios()
