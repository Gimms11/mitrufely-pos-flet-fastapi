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

class CategoriasView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.categorias = []
        self.editing_id = None

    def build(self):
        self.new_btn = ft.ElevatedButton(
            "Nueva Categoría",
            icon=ft.Icons.ADD,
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
                                    "Categorías de Productos",
                                    size=24,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXT_PRIMARY,
                                ),
                                ft.Text(
                                    "Gestione las categorías para organizar el inventario y catálogo.",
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

        self.page.run_task(self._load_categorias)

        return self.view_column

    async def _load_categorias(self):
        self.table_container.content = ft.ProgressRing(color=PRIMARY)
        self.table_container.alignment = ft.alignment.center
        self.page.update()

        try:
            self.categorias = await api_client.get("/categorias/")

            if not self.categorias:
                self.table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.CATEGORY_OUTLINED, size=48, color=TEXT_SECONDARY),
                        ft.Text("No se encontraron categorías.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for c in self.categorias:
                    def make_edit_handler(cat):
                        return lambda e: self.page.run_task(self._open_edit_modal, cat)

                    def make_delete_handler(cat):
                        return lambda e: self.page.run_task(self._confirm_delete, cat)

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(str(c.get("id_categoria", "")))),
                                ft.DataCell(ft.Text(c.get("nombre", ""))),
                                ft.DataCell(ft.Text(c.get("descripcion") or "-")),
                                ft.DataCell(
                                    ft.Row(
                                        [
                                            ft.IconButton(
                                                ft.Icons.EDIT,
                                                icon_color=PRIMARY,
                                                on_click=make_edit_handler(c),
                                                tooltip="Editar",
                                            ),
                                            ft.IconButton(
                                                ft.Icons.DELETE,
                                                icon_color=ERROR,
                                                on_click=make_delete_handler(c),
                                                tooltip="Eliminar",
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
                                        ft.DataColumn(ft.Text("Nombre")),
                                        ft.DataColumn(ft.Text("Descripción")),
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
                    ft.Text(f"Error al cargar categorías: {str(ex)}", color=ERROR),
                    ft.ElevatedButton("Reintentar", on_click=lambda e: self.page.run_task(self._load_categorias)),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )

        self.page.update()

    async def _open_create_modal(self, e):
        self.editing_id = None
        await self._show_category_dialog(None)

    async def _open_edit_modal(self, cat):
        self.editing_id = cat["id_categoria"]
        await self._show_category_dialog(cat)

    async def _show_category_dialog(self, data):
        is_edit = data is not None

        self.dlg_nombre = ft.TextField(
            label="Nombre de la Categoría",
            value=data.get("nombre", "") if is_edit else "",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_descripcion = ft.TextField(
            label="Descripción",
            value=data.get("descripcion", "") if is_edit else "",
            multiline=True,
            min_lines=2,
            max_lines=4,
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_error_text = ft.Text("", color=ERROR, size=13)
        self.dlg_cancel_btn = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(self.dialog))
        self.dlg_save_btn = ft.ElevatedButton(
            "Guardar",
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._save_category),
        )

        self.dialog = ft.AlertDialog(
            title=ft.Text("Editar Categoría" if is_edit else "Nueva Categoría"),
            content=ft.Column(
                [
                    self.dlg_nombre,
                    self.dlg_descripcion,
                    self.dlg_error_text,
                ],
                spacing=15,
                height=220,
                width=400,
            ),
            actions=[
                self.dlg_cancel_btn,
                self.dlg_save_btn,
            ],
        )

        self.page.open(self.dialog)

    async def _save_category(self, e=None):
        from app.widgets.forms import validate_required, mark_field_error, clear_field, mark_field_ok

        self.dlg_error_text.value = ""
        clear_field(self.dlg_nombre, self.dlg_error_text)
        self.page.update()

        nombre, err = validate_required(self.dlg_nombre.value, "El nombre de la categoria")
        if err:
            mark_field_error(self.dlg_nombre, err, self.dlg_error_text)
            return
        mark_field_ok(self.dlg_nombre)

        descripcion = (self.dlg_descripcion.value or "").strip() or None

        payload = {
            "nombre": nombre,
            "descripcion": descripcion,
        }

        self.dlg_save_btn.disabled = True
        self.dlg_cancel_btn.disabled = True
        self.page.update()

        try:
            if self.editing_id:
                await api_client.put(f"/categorias/{self.editing_id}", json=payload)
            else:
                await api_client.post("/categorias/", json=payload)

            self.page.close(self.dialog)
            await self._load_categorias()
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

    async def _confirm_delete(self, cat):
        id_cat = cat["id_categoria"]
        nombre = cat["nombre"]

        async def run_delete(e=None):
            btn_eliminar.disabled = True
            btn_cancelar.disabled = True
            self.page.update()
            try:
                await api_client.delete(f"/categorias/{id_cat}")
                self.page.close(confirm_dlg)
                await self._load_categorias()
            except APIError as ex:
                self.page.close(confirm_dlg)
                self._show_toast(f"Error: {ex.message}", ERROR)
                await self._load_categorias()
            except Exception as ex:
                self.page.close(confirm_dlg)
                self._show_toast("Error de conexión", ERROR)
                await self._load_categorias()

        btn_cancelar = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(confirm_dlg))
        btn_eliminar = ft.ElevatedButton("Eliminar", style=ft.ButtonStyle(bgcolor=ERROR, color=ft.Colors.WHITE), on_click=run_delete)

        confirm_dlg = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text(f"¿Está seguro de que desea eliminar la categoría '{nombre}'? Esta acción no se puede deshacer."),
            actions=[
                btn_cancelar,
                btn_eliminar,
            ],
        )

        self.page.open(confirm_dlg)

    def _show_toast(self, text, color):
        from app.widgets.notify import notify_by_color
        notify_by_color(self.page, text, color)
