import flet as ft
from app.services.api_client import api_client, APIError
from app.design_system import (
    BURGUNDY as PRIMARY,
    BURGUNDY_DARK as PRIMARY_DARK,
    BONE as SURFACE,
    BONE,
    INK as TEXT_PRIMARY,
    INK_500 as TEXT_SECONDARY,
    OUTLINE,
    SUCCESS,
    ERROR,
    WARNING,
    ELEVATION_1,
    BURGUNDY_TINT,
)

class ProductosView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.productos = []
        self.categorias = []
        self.total_productos = 0
        self.pagina_actual = 1
        self.limite = 10
        self.search_query = ""
        self.selected_category_id = None
        self.incluir_inactivos = False
        self.editing_id = None

    def build(self):
        # UI controls
        self.search_input = ft.TextField(
            label="Buscar por Nombre",
            hint_text="Escriba y presione Enter o Buscar",
            on_submit=self._on_search_submit,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            col={"xs": 12, "sm": 6, "md": 4},
        )

        self.category_filter = ft.Dropdown(
            label="Categoría",
            on_change=self._on_category_filter_change,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            col={"xs": 12, "sm": 6, "md": 3},
        )

        self.inactivos_checkbox = ft.Checkbox(
            label="Incluir Inactivos",
            value=False,
            on_change=self._on_inactivos_change,
            col={"xs": 12, "sm": 4, "md": 2},
        )

        self.search_btn = ft.ElevatedButton(
            "Buscar",
            icon=ft.Icons.SEARCH,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=BONE),
            on_click=self._on_search_submit,
            height=48,
            col={"xs": 6, "sm": 4, "md": 1.5},
        )
        self.clear_btn = ft.ElevatedButton(
            "Limpiar",
            icon=ft.Icons.CLEAR,
            style=ft.ButtonStyle(bgcolor=OUTLINE, color=TEXT_PRIMARY),
            on_click=self._on_search_clear,
            height=48,
            col={"xs": 6, "sm": 4, "md": 1.5},
        )
        self.new_btn = ft.ElevatedButton(
            "Nuevo Producto",
            icon=ft.Icons.ADD,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=BONE),
            on_click=self._open_create_modal,
        )

        self.table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=50,
            expand=True,
        )

        self.prev_btn = ft.IconButton(
            ft.Icons.ARROW_BACK,
            disabled=True,
            on_click=self._prev_page,
            tooltip="Página anterior",
        )
        self.next_btn = ft.IconButton(
            ft.Icons.ARROW_FORWARD,
            disabled=True,
            on_click=self._next_page,
            tooltip="Página siguiente",
        )
        self.page_indicator = ft.Text("Página 1", size=13, color=TEXT_SECONDARY)

        pagination_row = ft.Row(
            [
                self.prev_btn,
                self.page_indicator,
                self.next_btn,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=10,
        )

        # Main Layout
        self.view_column = ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(
                                    "Catálogo de Productos",
                                    size=24,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXT_PRIMARY,
                                ),
                                ft.Text(
                                    "Administre productos, controle stocks mínimos y filtre por categorías.",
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
                    content=ft.ResponsiveRow(
                        [
                            self.search_input,
                            self.category_filter,
                            self.inactivos_checkbox,
                            self.search_btn,
                            self.clear_btn,
                        ],
                        spacing=10,
                        run_spacing=10,
                    ),
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=15,
                    shadow=ELEVATION_1,
                ),
                ft.Container(height=10),
                ft.Container(
                    content=self.table_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=10,
                    shadow=ELEVATION_1,
                ),
                pagination_row,
            ],
            expand=True,
            spacing=0,
        )

        self.page.run_task(self._initial_load)

        return self.view_column

    async def _initial_load(self):
        await self._load_categories_list()
        await self._load_productos()

    async def _load_categories_list(self):
        try:
            self.categorias = await api_client.get("/categorias/")
            options = [ft.dropdown.Option("ALL", "Todas las categorías")]
            for cat in self.categorias:
                options.append(ft.dropdown.Option(str(cat["id_categoria"]), cat["nombre"]))
            self.category_filter.options = options
            self.category_filter.value = "ALL"
        except Exception:
            pass # Keep empty options if failed

    def _set_loading_state(self, loading: bool):
        self.search_input.disabled = loading
        self.category_filter.disabled = loading
        self.inactivos_checkbox.disabled = loading
        self.search_btn.disabled = loading
        self.clear_btn.disabled = loading
        self.new_btn.disabled = loading
        self.prev_btn.disabled = loading or self.pagina_actual <= 1
        total_paginas = max(1, (self.total_productos + self.limite - 1) // self.limite)
        self.next_btn.disabled = loading or self.pagina_actual >= total_paginas
        self.page.update()

    async def _load_productos(self):
        self._set_loading_state(True)
        self.table_container.content = ft.ProgressRing(color=PRIMARY)
        self.table_container.alignment = ft.alignment.center
        self.page.update()

        try:
            params = {
                "pagina": self.pagina_actual,
                "limite": self.limite,
                "incluir_inactivos": self.incluir_inactivos,
            }
            if self.search_query:
                params["q"] = self.search_query
            if self.selected_category_id and self.selected_category_id != "ALL":
                params["id_categoria"] = int(self.selected_category_id)

            res = await api_client.get("/productos/", params=params)
            self.productos = res.get("items", [])
            self.total_productos = res.get("total", 0)

            if not self.productos:
                self.table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.INVENTORY_OUTLINED, size=48, color=TEXT_SECONDARY),
                        ft.Text("No se encontraron productos.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for p in self.productos:
                    stock_actual = p.get("stock_actual", 0)
                    stock_minimo = p.get("stock_minimo", 0)
                    
                    # Low stock highlight
                    is_low_stock = stock_actual <= stock_minimo
                    stock_color = ERROR if is_low_stock else TEXT_PRIMARY
                    stock_weight = ft.FontWeight.BOLD if is_low_stock else ft.FontWeight.NORMAL

                    estado_text = "Activo" if p.get("estado", True) else "Inactivo"
                    estado_color = SUCCESS if p.get("estado", True) else TEXT_SECONDARY

                    def make_edit_handler(prod):
                        return lambda e: self.page.run_task(self._open_edit_modal, prod)

                    def make_delete_handler(prod):
                        return lambda e: self.page.run_task(self._confirm_delete_product, prod)

                    img_url = p.get("imagen_url")
                    if img_url:
                        lead = ft.Container(
                            content=ft.Image(src=img_url, fit=ft.ImageFit.COVER, width=32, height=32, border_radius=4),
                            width=32, height=32,
                        )
                    else:
                        lead = ft.Container(
                            content=ft.Icon(ft.Icons.BAKERY_DINING, size=18, color=PRIMARY),
                            width=32, height=32, bgcolor=BURGUNDY_TINT, border_radius=4,
                            alignment=ft.alignment.center,
                        )
                    nombre_celda = ft.Row([lead, ft.Text(p.get("nombre", ""))], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER)

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"P{p.get('id_producto', ''):03d}")),
                                ft.DataCell(nombre_celda),
                                ft.DataCell(ft.Text(p.get("categoria") or "-")),
                                ft.DataCell(ft.Text(f"S/. {float(p.get('precio', 0)):.2f}")),
                                ft.DataCell(
                                    ft.Text(
                                        str(stock_actual),
                                        color=stock_color,
                                        weight=stock_weight,
                                    )
                                ),
                                ft.DataCell(ft.Text(str(stock_minimo))),
                                ft.DataCell(ft.Text(estado_text, color=estado_color, weight=ft.FontWeight.W_600)),
                                ft.DataCell(
                                    ft.Row(
                                        [
                                            ft.IconButton(
                                                ft.Icons.EDIT,
                                                icon_color=PRIMARY,
                                                on_click=make_edit_handler(p),
                                                tooltip="Editar Producto",
                                            ),
                                            ft.IconButton(
                                                ft.Icons.DELETE,
                                                icon_color=ERROR,
                                                on_click=make_delete_handler(p),
                                                tooltip="Desactivar Producto",
                                                visible=p.get("estado", True),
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
                                        ft.DataColumn(ft.Text("Código")),
                                        ft.DataColumn(ft.Text("Nombre")),
                                        ft.DataColumn(ft.Text("Categoría")),
                                        ft.DataColumn(ft.Text("Precio")),
                                        ft.DataColumn(ft.Text("Stock")),
                                        ft.DataColumn(ft.Text("Stock Min")),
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

            # Update pagination controls
            total_paginas = max(1, (self.total_productos + self.limite - 1) // self.limite)
            self.page_indicator.value = f"Página {self.pagina_actual} de {total_paginas} (Total: {self.total_productos})"

        except Exception as ex:
            self.table_container.content = ft.Column(
                [
                    ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=ERROR),
                    ft.Text(f"Error al cargar productos: {str(ex)}", color=ERROR),
                    ft.ElevatedButton("Reintentar", on_click=lambda e: self.page.run_task(self._load_productos)),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        finally:
            self._set_loading_state(False)

        self.page.update()

    async def _on_search_submit(self, e):
        self.search_query = (self.search_input.value or "").strip()
        self.pagina_actual = 1
        await self._load_productos()

    async def _on_category_filter_change(self, e):
        self.selected_category_id = self.category_filter.value
        self.pagina_actual = 1
        await self._load_productos()

    async def _on_inactivos_change(self, e):
        self.incluir_inactivos = self.inactivos_checkbox.value
        self.pagina_actual = 1
        await self._load_productos()

    async def _on_search_clear(self, e):
        self.search_input.value = ""
        self.search_query = ""
        self.category_filter.value = "ALL"
        self.selected_category_id = "ALL"
        self.inactivos_checkbox.value = False
        self.incluir_inactivos = False
        self.pagina_actual = 1
        await self._load_productos()

    async def _prev_page(self, e):
        if self.pagina_actual > 1:
            self.pagina_actual -= 1
            await self._load_productos()

    async def _next_page(self, e):
        total_paginas = (self.total_productos + self.limite - 1) // self.limite
        if self.pagina_actual < total_paginas:
            self.pagina_actual += 1
            await self._load_productos()

    # Modal Form for Creation / Edit
    async def _open_create_modal(self, e):
        self.editing_id = None
        await self._show_product_dialog(None)

    async def _open_edit_modal(self, product_data):
        self.editing_id = product_data["id_producto"]
        await self._show_product_dialog(product_data)

    async def _show_product_dialog(self, data):
        is_edit = data is not None

        # Build dropdown options for dialog
        cat_options = []
        for cat in self.categorias:
            cat_options.append(ft.dropdown.Option(str(cat["id_categoria"]), cat["nombre"]))

        self.dlg_categoria = ft.Dropdown(
            label="Categoría",
            value=str(data.get("id_categoria", "")) if is_edit else None,
            options=cat_options,
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_nombre = ft.TextField(
            label="Nombre del Producto",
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
            max_lines=3,
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_precio = ft.TextField(
            label="Precio (S/.)",
            value=f"{float(data.get('precio', 0.0)):.2f}" if is_edit else "",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_stock_min = ft.TextField(
            label="Stock Mínimo",
            value=str(data.get("stock_minimo", "5")) if is_edit else "5",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_imagen_url = ft.TextField(
            label="URL de Imagen (Opcional)",
            value=data.get("imagen_url", "") if is_edit and data.get("imagen_url") else "",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_estado = ft.Switch(
            label="Producto Activo",
            value=data.get("estado", True) if is_edit else True,
        )

        self.dlg_error_text = ft.Text("", color=ERROR, size=13)
        self.dlg_cancel_btn = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(self.dialog))
        self.dlg_save_btn = ft.ElevatedButton(
            "Guardar",
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=BONE),
            on_click=lambda e: self.page.run_task(self._save_product),
        )

        self.dialog = ft.AlertDialog(
            title=ft.Text("Editar Producto" if is_edit else "Nuevo Producto"),
            content=ft.Column(
                [
                    ft.Row([self.dlg_nombre]),
                    ft.Row([self.dlg_categoria]),
                    ft.Row([self.dlg_precio, self.dlg_stock_min]),
                    ft.Row([self.dlg_descripcion]),
                    ft.Row([self.dlg_imagen_url]),
                    ft.Row([self.dlg_estado]),
                    self.dlg_error_text,
                ],
                spacing=10,
                height=380,
                width=500,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                self.dlg_cancel_btn,
                self.dlg_save_btn,
            ],
        )

        self.page.open(self.dialog)

    async def _save_product(self, e=None):
        from app.widgets.forms import (
            validate_required, validate_money, validate_int,
            mark_field_error, clear_field, mark_field_ok,
        )

        # Limpiar errores visuales previos
        self.dlg_error_text.value = ""
        for f in (self.dlg_categoria, self.dlg_nombre, self.dlg_precio, self.dlg_stock_min):
            clear_field(f, self.dlg_error_text)
        self.page.update()

        cat_id = self.dlg_categoria.value
        if not cat_id:
            mark_field_error(self.dlg_categoria, "Seleccione una categoria.", self.dlg_error_text)
            return

        nombre, err_nom = validate_required(self.dlg_nombre.value, "El nombre del producto")
        if err_nom:
            mark_field_error(self.dlg_nombre, err_nom, self.dlg_error_text)
            return

        precio, err_precio = validate_money(self.dlg_precio.value, "El precio", min_val=0.01)
        if err_precio:
            mark_field_error(self.dlg_precio, err_precio, self.dlg_error_text)
            return

        stock_minimo, err_stock = validate_int(self.dlg_stock_min.value, "El stock minimo", min_val=0)
        if err_stock:
            mark_field_error(self.dlg_stock_min, err_stock, self.dlg_error_text)
            return

        # Marcar OK
        mark_field_ok(self.dlg_categoria)
        mark_field_ok(self.dlg_nombre)
        mark_field_ok(self.dlg_precio)
        mark_field_ok(self.dlg_stock_min)

        descripcion = (self.dlg_descripcion.value or "").strip() or None
        img_url = (self.dlg_imagen_url.value or "").strip() or None
        estado = self.dlg_estado.value

        payload = {
            "id_categoria": int(cat_id),
            "nombre": nombre,
            "descripcion": descripcion,
            "precio": float(precio),
            "stock_minimo": stock_minimo,
            "imagen_url": img_url,
            "estado": estado,
        }

        self.dlg_save_btn.disabled = True
        self.dlg_cancel_btn.disabled = True
        self.page.update()

        try:
            if self.editing_id:
                await api_client.put(f"/productos/{self.editing_id}", json=payload)
            else:
                await api_client.post("/productos/", json=payload)

            self.page.close(self.dialog)
            await self._load_productos()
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

    async def _confirm_delete_product(self, prod):
        id_prod = prod["id_producto"]
        nombre = prod["nombre"]

        async def run_delete(e=None):
            btn_desactivar.disabled = True
            btn_cancelar.disabled = True
            self.page.update()
            try:
                await api_client.delete(f"/productos/{id_prod}")
                self.page.close(confirm_dlg)
                await self._load_productos()
            except APIError as ex:
                self.page.close(confirm_dlg)
                self._show_toast(f"Error: {ex.message}", ERROR)
                await self._load_productos()
            except Exception as ex:
                self.page.close(confirm_dlg)
                self._show_toast("Error de conexión", ERROR)
                await self._load_productos()

        btn_cancelar = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(confirm_dlg))
        btn_desactivar = ft.ElevatedButton("Desactivar", style=ft.ButtonStyle(bgcolor=ERROR, color=BONE), on_click=run_delete)

        confirm_dlg = ft.AlertDialog(
            title=ft.Text("Confirmar Desactivación de Producto"),
            content=ft.Text(f"¿Está seguro de que desea desactivar el producto '{nombre}'? Esta acción marcará todos sus lotes asociados como eliminados."),
            actions=[
                btn_cancelar,
                btn_desactivar,
            ],
        )

        self.page.open(confirm_dlg)

    def _show_toast(self, text, color):
        from app.widgets.notify import notify_by_color
        notify_by_color(self.page, text, color)

