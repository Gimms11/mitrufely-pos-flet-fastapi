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
import datetime

class InventarioView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.lotes = []
        self.kardex_movements = []
        self.productos = []

    def build(self):
        # Tabs
        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=300,
            tabs=[
                ft.Tab(text="Lotes", icon=ft.Icons.INVENTORY, content=self._build_lotes_tab()),
                ft.Tab(text="Kardex (Movimientos)", icon=ft.Icons.HISTORY, content=self._build_kardex_tab()),
            ],
            expand=True,
            on_change=self._on_tab_change,
        )

        self.page.run_task(self._initial_load)

        return self.tabs

    async def _initial_load(self):
        await self._load_products_list()
        await self._load_lotes()

    async def _load_products_list(self):
        try:
            # Fetch products to populate dropdowns (limit to 100 to get all active ones)
            res = await api_client.get("/productos/", params={"limite": 100})
            self.productos = res.get("items", [])
        except Exception:
            pass

    async def _on_tab_change(self, e):
        if self.tabs.selected_index == 0:
            await self._load_lotes()
        else:
            await self._load_kardex()

    # --- LOTES TAB ---
    def _build_lotes_tab(self):
        self.lotes_product_filter = ft.Dropdown(
            label="Producto",
            on_change=lambda e: self.page.run_task(self._load_lotes),
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            col={"xs": 12, "sm": 6, "md": 6},
        )

        self.lotes_state_filter = ft.Dropdown(
            label="Estado Lote",
            value="ALL",
            options=[
                ft.dropdown.Option("ALL", "Todos"),
                ft.dropdown.Option("activo", "Activo"),
                ft.dropdown.Option("vencido", "Vencido"),
                ft.dropdown.Option("proximo_vencer", "Próximo a Vencer"),
            ],
            on_change=lambda e: self.page.run_task(self._load_lotes),
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            col={"xs": 12, "sm": 6, "md": 6},
        )

        self.new_lote_btn = ft.ElevatedButton(
            "Registrar Lote",
            icon=ft.Icons.ADD_BOX,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=self._open_new_lote_modal,
        )

        self.lotes_table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=50,
            expand=True,
        )

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Row(
                    [
                        ft.Text("Ingreso y Gestión de Lotes", size=18, weight=ft.FontWeight.BOLD),
                        self.new_lote_btn,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=10),
                ft.Container(
                    content=ft.ResponsiveRow(
                        [
                            self.lotes_product_filter,
                            self.lotes_state_filter,
                        ],
                        spacing=10,
                        run_spacing=10,
                    ),
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=15,
                    shadow=ft.BoxShadow(
                        spread_radius=1,
                        blur_radius=10,
                        color=ft.Colors.with_opacity(0.02, ft.Colors.BLACK),
                    ),
                ),
                ft.Container(height=10),
                ft.Container(
                    content=self.lotes_table_container,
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
        )

    async def _load_lotes(self):
        self.lotes_product_filter.disabled = True
        self.lotes_state_filter.disabled = True
        self.new_lote_btn.disabled = True
        self.lotes_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.lotes_table_container.alignment = ft.alignment.center
        self.page.update()

        try:
            # Update product filter options dynamically if needed
            prod_options = [ft.dropdown.Option("ALL", "Todos los productos")]
            for p in self.productos:
                prod_options.append(ft.dropdown.Option(str(p["id_producto"]), p["nombre"]))
            self.lotes_product_filter.options = prod_options
            if not self.lotes_product_filter.value:
                self.lotes_product_filter.value = "ALL"

            params = {}
            if self.lotes_product_filter.value and self.lotes_product_filter.value != "ALL":
                params["id_producto"] = int(self.lotes_product_filter.value)
            
            state_val = self.lotes_state_filter.value
            if state_val and state_val != "ALL":
                if state_val == "proximo_vencer":
                    params["proximos_vencer"] = True
                else:
                    params["estado"] = state_val

            self.lotes = await api_client.get("/lotes/", params=params)

            if not self.lotes:
                self.lotes_table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.INVENTORY_2_OUTLINED, size=48, color=TEXT_SECONDARY),
                        ft.Text("No se encontraron lotes registrados.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for l in self.lotes:
                    estado_str = (l.get("estado") or "activo").lower()
                    # format dates
                    f_ingreso = l.get("fecha_ingreso", "")[:10]
                    f_vencimiento = l.get("fecha_vencimiento", "")[:10]

                    if estado_str == "vencido":
                        badge_color = ERROR
                        estado_label = "VENCIDO"
                    elif estado_str == "proximo_vencer":
                        badge_color = WARNING
                        estado_label = "POR VENCER"
                    elif estado_str == "agotado":
                        badge_color = TEXT_SECONDARY
                        estado_label = "AGOTADO"
                    else:
                        badge_color = SUCCESS
                        estado_label = "ACTIVO"

                    def make_delete_handler(lote_data):
                        return lambda e: self.page.run_task(self._confirm_delete_lote, lote_data)

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"L{l.get('id_lote', ''):03d}")),
                                ft.DataCell(ft.Text(l.get("producto") or "-")),
                                ft.DataCell(ft.Text(str(l.get("cantidad_inicial", 0)))),
                                ft.DataCell(ft.Text(str(l.get("stock_actual", 0)))),
                                ft.DataCell(ft.Text(f_ingreso)),
                                ft.DataCell(ft.Text(f_vencimiento)),
                                ft.DataCell(ft.Text(estado_label, color=badge_color, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(
                                    ft.IconButton(
                                        ft.Icons.DELETE,
                                        icon_color=ERROR,
                                        on_click=make_delete_handler(l),
                                        tooltip="Eliminar Lote",
                                    )
                                ),
                            ]
                        )
                    )

                self.lotes_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=[
                                        ft.DataColumn(ft.Text("Lote")),
                                        ft.DataColumn(ft.Text("Producto")),
                                        ft.DataColumn(ft.Text("Cant. Inicial")),
                                        ft.DataColumn(ft.Text("Stock Actual")),
                                        ft.DataColumn(ft.Text("Ingreso")),
                                        ft.DataColumn(ft.Text("Vencimiento")),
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
                self.lotes_table_container.alignment = ft.alignment.top_left

        except Exception as ex:
            self.lotes_table_container.content = ft.Column(
                [
                    ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=ERROR),
                    ft.Text(f"Error al cargar lotes: {str(ex)}", color=ERROR),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        finally:
            self.lotes_product_filter.disabled = False
            self.lotes_state_filter.disabled = False
            self.new_lote_btn.disabled = False
            self.page.update()

    async def _open_new_lote_modal(self, e):
        prod_options = []
        for p in self.productos:
            prod_options.append(ft.dropdown.Option(str(p["id_producto"]), p["nombre"]))

        self.dlg_lote_prod = ft.Dropdown(
            label="Seleccionar Producto",
            options=prod_options,
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.dlg_lote_cant = ft.TextField(
            label="Cantidad Inicial",
            value="",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        today = datetime.date.today()
        min_venc_dt = datetime.datetime.combine(today, datetime.time.min)
        max_ing_dt = datetime.datetime.combine(today, datetime.time.max)
        default_venc_dt = datetime.datetime.combine(today + datetime.timedelta(days=365), datetime.time.min)
        default_ing_dt = datetime.datetime.combine(today, datetime.time.min)

        self.dlg_lote_venc_picker = ft.DatePicker(
            on_change=self._on_lote_venc_change,
            first_date=min_venc_dt,
            last_date=datetime.datetime(2035, 12, 31),
            value=default_venc_dt,
        )
        self.dlg_lote_ing_picker = ft.DatePicker(
            on_change=self._on_lote_ing_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=max_ing_dt,
            value=default_ing_dt,
        )
        self.page.overlay.append(self.dlg_lote_venc_picker)
        self.page.overlay.append(self.dlg_lote_ing_picker)

        self.dlg_lote_venc = ft.TextField(
            label="Fecha Vencimiento",
            hint_text="Seleccione con el calendario",
            value="",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.dlg_lote_venc_picker),
        )

        self.dlg_lote_ing = ft.TextField(
            label="Fecha Ingreso (Opcional)",
            hint_text="Vacío = Hoy",
            value="",
            expand=True,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.dlg_lote_ing_picker),
        )

        self.dlg_lote_error_text = ft.Text("", color=ERROR, size=13)
        self.dlg_lote_cancel_btn = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(self.lote_dialog))
        self.dlg_lote_save_btn = ft.ElevatedButton(
            "Registrar",
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._save_lote),
        )

        self.lote_dialog = ft.AlertDialog(
            title=ft.Text("Registrar Ingreso de Lote"),
            content=ft.Column(
                [
                    self.dlg_lote_prod,
                    self.dlg_lote_cant,
                    self.dlg_lote_venc,
                    self.dlg_lote_ing,
                    self.dlg_lote_error_text,
                ],
                spacing=12,
                height=320,
                width=450,
            ),
            actions=[
                self.dlg_lote_cancel_btn,
                self.dlg_lote_save_btn,
            ],
        )

        self.page.open(self.lote_dialog)

    async def _save_lote(self, e=None):
        prod_id = self.dlg_lote_prod.value
        cant_str = (self.dlg_lote_cant.value or "").strip()
        venc_str = (self.dlg_lote_venc.value or "").strip()
        ing_str = (self.dlg_lote_ing.value or "").strip() or None

        if not prod_id:
            self.dlg_lote_error_text.value = "Seleccione un producto."
            self.page.update()
            return

        try:
            cantidad = int(cant_str)
            if cantidad <= 0:
                raise ValueError()
        except ValueError:
            self.dlg_lote_error_text.value = "La cantidad debe ser un número entero mayor a 0."
            self.page.update()
            return

        try:
            fecha_vencimiento = datetime.datetime.strptime(venc_str, "%Y-%m-%d").isoformat()
        except ValueError:
            self.dlg_lote_error_text.value = "Seleccione una fecha de vencimiento válida."
            self.page.update()
            return

        fecha_ingreso = None
        if ing_str:
            try:
                fecha_ingreso = datetime.datetime.strptime(ing_str, "%Y-%m-%d").isoformat()
            except ValueError:
                self.dlg_lote_error_text.value = "Fecha de ingreso inválida."
                self.page.update()
                return

        payload = {
            "id_producto": int(prod_id),
            "fecha_vencimiento": fecha_vencimiento,
            "cantidad_inicial": cantidad,
        }
        if fecha_ingreso:
            payload["fecha_ingreso"] = fecha_ingreso

        self.dlg_lote_save_btn.disabled = True
        self.dlg_lote_cancel_btn.disabled = True
        self.page.update()

        try:
            await api_client.post("/lotes/", json=payload)
            self.page.close(self.lote_dialog)
            # reload active tab list
            await self._load_lotes()
        except APIError as ex:
            self.dlg_lote_error_text.value = ex.message
            self.dlg_lote_save_btn.disabled = False
            self.dlg_lote_cancel_btn.disabled = False
            self.page.update()
        except Exception as ex:
            self.dlg_lote_error_text.value = f"Error al guardar: {str(ex)}"
            self.dlg_lote_save_btn.disabled = False
            self.dlg_lote_cancel_btn.disabled = False
            self.page.update()

    async def _confirm_delete_lote(self, lote_data):
        id_lote = lote_data["id_lote"]
        prod_name = lote_data.get("producto")

        async def run_delete(e=None):
            btn_eliminar.disabled = True
            btn_cancelar.disabled = True
            self.page.update()
            try:
                await api_client.delete(f"/lotes/{id_lote}")
                self.page.close(confirm_dlg)
                await self._load_lotes()
            except APIError as ex:
                self.page.close(confirm_dlg)
                self._show_toast(f"Error: {ex.message}", ERROR)
                await self._load_lotes()
            except Exception as ex:
                self.page.close(confirm_dlg)
                self._show_toast("Error de conexión", ERROR)
                await self._load_lotes()

        btn_cancelar = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(confirm_dlg))
        btn_eliminar = ft.ElevatedButton("Eliminar", style=ft.ButtonStyle(bgcolor=ERROR, color=ft.Colors.WHITE), on_click=run_delete)

        confirm_dlg = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación de Lote"),
            content=ft.Text(f"¿Está seguro de que desea eliminar el lote L{id_lote:03d} del producto '{prod_name}'? Se realizará un soft-delete del lote en el sistema."),
            actions=[
                btn_cancelar,
                btn_eliminar,
            ],
        )

        self.page.open(confirm_dlg)

    def _show_toast(self, text, color):
        from app.widgets.notify import notify_by_color
        notify_by_color(self.page, text, color)


    # --- KARDEX TAB ---
    def _build_kardex_tab(self):
        self.kardex_product_filter = ft.Dropdown(
            label="Producto",
            on_change=lambda e: self.page.run_task(self._load_kardex),
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            col={"xs": 12, "sm": 6, "md": 6},
        )

        self.kardex_type_filter = ft.Dropdown(
            label="Tipo Movimiento",
            value="ALL",
            options=[
                ft.dropdown.Option("ALL", "Todos"),
                ft.dropdown.Option("entrada", "Entrada (Lote, ajuste)"),
                ft.dropdown.Option("salida", "Salida (Venta, merma)"),
            ],
            on_change=lambda e: self.page.run_task(self._load_kardex),
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            col={"xs": 12, "sm": 6, "md": 6},
        )

        self.kardex_table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=50,
            expand=True,
        )

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Text("Kardex de Inventario - Historial de Movimientos", size=18, weight=ft.FontWeight.BOLD),
                ft.Container(height=10),
                ft.Container(
                    content=ft.ResponsiveRow(
                        [
                            self.kardex_product_filter,
                            self.kardex_type_filter,
                        ],
                        spacing=10,
                        run_spacing=10,
                    ),
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=15,
                    shadow=ft.BoxShadow(
                        spread_radius=1,
                        blur_radius=10,
                        color=ft.Colors.with_opacity(0.02, ft.Colors.BLACK),
                    ),
                ),
                ft.Container(height=10),
                ft.Container(
                    content=self.kardex_table_container,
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
        )

    async def _load_kardex(self):
        self.kardex_product_filter.disabled = True
        self.kardex_type_filter.disabled = True
        self.kardex_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.kardex_table_container.alignment = ft.alignment.center
        self.page.update()

        try:
            # Update product filter options dynamically
            prod_options = [ft.dropdown.Option("ALL", "Todos los productos")]
            for p in self.productos:
                prod_options.append(ft.dropdown.Option(str(p["id_producto"]), p["nombre"]))
            self.kardex_product_filter.options = prod_options
            if not self.kardex_product_filter.value:
                self.kardex_product_filter.value = "ALL"

            params = {}
            if self.kardex_product_filter.value and self.kardex_product_filter.value != "ALL":
                params["id_producto"] = int(self.kardex_product_filter.value)
            
            type_val = self.kardex_type_filter.value
            if type_val and type_val != "ALL":
                params["tipo"] = type_val

            self.kardex_movements = await api_client.get("/kardex/", params=params)

            if not self.kardex_movements:
                self.kardex_table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.HISTORY_TOGGLE_OFF, size=48, color=TEXT_SECONDARY),
                        ft.Text("No hay movimientos registrados en el Kardex.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for m in self.kardex_movements:
                    tipo_str = m.get("tipo_movimiento") or "entrada"
                    cant = m.get("cantidad", 0)
                    fecha_str = m.get("fecha_movimiento", "")
                    # Format ISO to local readable datetime (e.g. YYYY-MM-DD HH:MM)
                    try:
                        dt = datetime.datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
                        fecha_formatted = dt.strftime("%Y-%m-%d %I:%M %p")
                    except Exception:
                        fecha_formatted = fecha_str[:16]

                    if tipo_str.upper() in ["INGRESO", "ENTRADA"]:
                        tipo_color = SUCCESS
                        tipo_label = "ENTRADA"
                        cant_prefix = "+"
                    elif tipo_str.upper() in ["VENTA", "MERMA", "SALIDA"]:
                        tipo_color = ERROR
                        tipo_label = "SALIDA"
                        cant_prefix = "-"
                    else:
                        if cant >= 0:
                            tipo_color = SUCCESS
                            tipo_label = "ENTRADA"
                            cant_prefix = "+"
                        else:
                            tipo_color = ERROR
                            tipo_label = "SALIDA"
                            cant_prefix = ""

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"M{m.get('id_movimiento', ''):04d}")),
                                ft.DataCell(ft.Text(m.get("producto") or "-")),
                                ft.DataCell(ft.Text(m.get("usuario") or "-")),
                                ft.DataCell(ft.Text(tipo_label, color=tipo_color, weight=ft.FontWeight.W_600)),
                                ft.DataCell(ft.Text(f"{cant_prefix}{cant}", color=tipo_color, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(ft.Text(m.get("justificacion") or "-")),
                                ft.DataCell(ft.Text(fecha_formatted)),
                            ]
                        )
                    )

                self.kardex_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=[
                                        ft.DataColumn(ft.Text("ID")),
                                        ft.DataColumn(ft.Text("Producto")),
                                        ft.DataColumn(ft.Text("Usuario")),
                                        ft.DataColumn(ft.Text("Tipo")),
                                        ft.DataColumn(ft.Text("Cantidad")),
                                        ft.DataColumn(ft.Text("Justificación")),
                                        ft.DataColumn(ft.Text("Fecha / Hora")),
                                    ],
                                    rows=rows,
                                )
                            ],
                            scroll=ft.ScrollMode.AUTO,
                        )
                    ],
                    expand=True,
                )
                self.kardex_table_container.alignment = ft.alignment.top_left

        except Exception as ex:
            self.kardex_table_container.content = ft.Column(
                [
                    ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=ERROR),
                    ft.Text(f"Error al cargar Kardex: {str(ex)}", color=ERROR),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        finally:
            self.kardex_product_filter.disabled = False
            self.kardex_type_filter.disabled = False
            self.page.update()

    def _on_lote_venc_change(self, e):
        if e.control.value:
            self.dlg_lote_venc.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_lote_ing_change(self, e):
        if e.control.value:
            self.dlg_lote_ing.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()
