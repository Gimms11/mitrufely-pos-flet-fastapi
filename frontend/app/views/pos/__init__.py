import flet as ft
from app.services.api_client import api_client, APIError
from app.stores.app_state import app_state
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
from app.utils import format_money, safe_float



class POSView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.products = []
        self.categories = []
        self.cart_items = []
        self.payments = []
        self.selected_client = None
        self.points_discount = 0.0
        self.points_to_use = 0
        self.points_rate = 0.05
        self.default_client_id = None
        self._submitting = False

        # History
        self.sales = []
        self.total_sales = 0
        self.sales_page = 1
        self.sales_limit = 10
        self.selected_sale = None

    def build(self):
        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=300,
            tabs=[
                ft.Tab(
                    text="Punto de Venta",
                    icon=ft.Icons.POINT_OF_SALE,
                    content=self._build_pos_tab(),
                ),
                ft.Tab(
                    text="Historial de Ventas",
                    icon=ft.Icons.HISTORY,
                    content=self._build_history_tab(),
                ),
            ],
            expand=True,
            on_change=self._on_tab_change,
        )

        # Load initial data
        self.page.run_task(self._initial_load)
        return self.tabs

    async def _initial_load(self):
        await self._load_categories()
        await self._load_products()
        await self._check_turno()
        await self._load_default_client()
        await self._load_points_rate()

    async def _check_turno(self):
        try:
            res = await api_client.get("/caja/turno-actual")
            app_state.turno_abierto = True
            app_state.turno_id = res.get("id_turno")
        except Exception:
            app_state.turno_abierto = False
            app_state.turno_id = None
        self._update_pos_controls_by_turno()

    def _update_pos_controls_by_turno(self):
        is_open = app_state.turno_abierto
        self.turno_alert_container.visible = not is_open
        # El boton siempre es clickeable; el handler valida y explica.
        self._calculate_totals()
        self.page.update()

    async def _load_default_client(self):
        """Determina el cliente por defecto para ventas sin cliente seleccionado.

        Estrategia robusta: busca 'Publico General'; si no existe, toma el
        primer cliente disponible. Asi evitamos depender de un id fijo (1)
        que puede no existir en la BD.
        """
        try:
            # 1. Buscar el cliente 'Publico General' por nombre
            res = await api_client.get(
                "/clientes/", params={"q": "Público General", "limite": 1}
            )
            items = res.get("items", [])
            if items:
                self.default_client_id = items[0]["id_cliente"]
                return

            # 2. Fallback: tomar el primer cliente disponible
            res = await api_client.get("/clientes/", params={"limite": 1})
            items = res.get("items", [])
            self.default_client_id = items[0]["id_cliente"] if items else None
        except Exception:
            self.default_client_id = None

    async def _load_points_rate(self):
        try:
            config = await api_client.get("/config/recompensas")
            self.points_rate = float(config.get("tasa_conversion", 0.05))
        except Exception:
            self.points_rate = 0.05

    async def _on_tab_change(self, e):
        if self.tabs.selected_index == 0:
            await self._load_products()
            await self._check_turno()
        else:
            await self._load_sales()

    async def _load_categories(self):
        try:
            self.categories = await api_client.get("/categorias/")
        except Exception:
            self.categories = []

    async def _load_products(self):
        try:
            res = await api_client.get("/productos/", params={"limite": 100})
            self.products = res.get("items", [])
            self._render_products_grid()
        except Exception as ex:
            self._show_toast(f"Error al cargar productos: {str(ex)}", ERROR)

    # --- TERMINAL POS ---
    def _build_pos_tab(self):
        self.turno_alert_container = ft.Container(
            padding=10,
            bgcolor=ft.Colors.with_opacity(0.1, ERROR),
            border_radius=8,
            visible=False,
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.WARNING, color=ERROR),
                    ft.Text(
                        "ATENCIÓN: Debe abrir un turno de caja para poder realizar ventas.",
                        color=ERROR,
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
            ),
        )

        # Filters
        self.prod_search = ft.TextField(
            label="Buscar Producto",
            hint_text="Nombre del producto...",
            expand=True,
            on_change=self._filter_products,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        self.cat_filter = ft.Dropdown(
            label="Categoría",
            width=180,
            on_change=self._filter_products,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        # Products grid
        self.products_grid = ft.GridView(
            expand=True,
            runs_count=3,
            max_extent=220,
            spacing=10,
            run_spacing=10,
        )

        # Client selection
        self.client_info_text = ft.Text(
            "Cliente: Público General", weight=ft.FontWeight.W_600, color=TEXT_PRIMARY
        )
        self.client_points_text = ft.Text("", size=12, color=PRIMARY)
        self.client_search_input = ft.TextField(
            label="DNI / RUC o Nombre",
            hint_text="Buscar cliente...",
            width=200,
            on_submit=self._on_client_search,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        # Cart Table
        self.cart_list = ft.Column(spacing=5, expand=True, scroll=ft.ScrollMode.AUTO)

        # Points discount
        self.use_points_checkbox = ft.Checkbox(
            label="Canjear Puntos",
            value=False,
            on_change=self._on_use_points_changed,
            disabled=True,
        )
        self.points_input = ft.TextField(
            label="Puntos a canjear",
            width=120,
            value="0",
            keyboard_type=ft.KeyboardType.NUMBER,
            disabled=True,
            on_change=self._clear_points_discount,
        )
        self.apply_points_btn = ft.IconButton(
            ft.Icons.CHECK,
            icon_color=PRIMARY,
            on_click=self._on_apply_points,
            tooltip="Aplicar canje",
            disabled=True,
        )

        # Receipt details
        self.doc_type_dropdown = ft.Dropdown(
            label="Comprobante",
            value="BOLETA",
            width=150,
            options=[
                ft.dropdown.Option("BOLETA"),
                ft.dropdown.Option("FACTURA"),
            ],
            on_change=self._on_doc_type_changed,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )

        # Totals
        self.subtotal_label = ft.Text("S/. 0.00", size=13, weight=ft.FontWeight.BOLD)
        self.discount_label = ft.Text("S/. 0.00", size=13, color=ERROR)
        self.igv_label = ft.Text("S/. 0.00", size=13, color=TEXT_SECONDARY)
        self.total_label = ft.Text(
            "S/. 0.00", size=20, weight=ft.FontWeight.BOLD, color=PRIMARY
        )

        # Payments list
        self.payment_type = ft.Dropdown(
            label="Método de Pago",
            value="EFECTIVO",
            width=130,
            options=[
                ft.dropdown.Option("EFECTIVO"),
                ft.dropdown.Option("YAPE"),
                ft.dropdown.Option("PLIN"),
                ft.dropdown.Option("TRANSFERENCIA"),
            ],
            on_change=self._on_payment_type_changed,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )
        self.payment_amount = ft.TextField(
            label="Monto",
            width=110,
            keyboard_type=ft.KeyboardType.NUMBER,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            on_change=self._on_payment_amount_change,
        )
        # Boton "Monto Exacto": autocompleta el saldo pendiente (evita errores de tipeo)
        self.exact_amount_btn = ft.TextButton(
            "Exacto",
            icon=ft.Icons.TASK_ALT,
            on_click=self._fill_exact_amount,
            tooltip="Rellenar con el monto exacto pendiente",
        )
        # Atajos rapidos de efectivo (denominaciones comunes en Peru)
        self.quick_20_btn = ft.TextButton("S/20", on_click=lambda e: self._set_payment_amount(20))
        self.quick_50_btn = ft.TextButton("S/50", on_click=lambda e: self._set_payment_amount(50))
        self.quick_100_btn = ft.TextButton("S/100", on_click=lambda e: self._set_payment_amount(100))
        self.payment_op_num = ft.TextField(
            label="Nro Operación",
            width=120,
            hint_text="Op. (req. digital)",
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )
        self.payments_column = ft.Column(spacing=3, scroll=ft.ScrollMode.AUTO)
        self.total_paid_label = ft.Text("S/. 0.00", size=13, weight=ft.FontWeight.W_600)
        self.pending_label = ft.Text(
            "S/. 0.00", size=13, weight=ft.FontWeight.W_600, color=ERROR
        )
        self.change_label = ft.Text(
            "S/. 0.00", size=13, weight=ft.FontWeight.W_600, color=SUCCESS
        )

        self.pay_btn = ft.ElevatedButton(
            "COBRAR",
            icon=ft.Icons.POINT_OF_SALE,
            width=320,
            height=56,
            style=ft.ButtonStyle(
                bgcolor=PRIMARY,
                color=ft.Colors.WHITE,
                shape=ft.RoundedRectangleBorder(radius=10),
                text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD),
            ),
            on_click=self._open_checkout_modal,
        )

        left_side = ft.Column(
            [
                self.turno_alert_container,
                ft.Row(
                    [
                        self.prod_search,
                        self.cat_filter,
                    ],
                    spacing=10,
                ),
                ft.Container(height=5),
                ft.Container(
                    content=self.products_grid,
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

        right_side = ft.Container(
            width=380,
            bgcolor=SURFACE,
            border_radius=12,
            padding=15,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=10,
                color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
            ),
            content=ft.Column(
                [
                    # Client Search Header
                    ft.Text(
                        "Cliente e Identificación",
                        weight=ft.FontWeight.BOLD,
                        size=14,
                        color=PRIMARY_DARK,
                    ),
                    ft.Row(
                        [
                            self.client_search_input,
                            ft.IconButton(
                                ft.Icons.SEARCH,
                                icon_color=PRIMARY,
                                on_click=self._on_client_search,
                                tooltip="Buscar",
                            ),
                            ft.IconButton(
                                ft.Icons.PERSON_ADD,
                                icon_color=PRIMARY,
                                on_click=self._open_quick_client_modal,
                                tooltip="Nuevo Cliente",
                            ),
                            ft.IconButton(
                                ft.Icons.CLEAR,
                                icon_color=ERROR,
                                on_click=self._clear_selected_client,
                                tooltip="Quitar cliente",
                            ),
                        ],
                        spacing=5,
                    ),
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    self.client_info_text,
                                    self.client_points_text,
                                ],
                                spacing=2,
                            )
                        ]
                    ),
                    ft.Divider(height=10),
                    # Cart Items
                    ft.Text(
                        "Carrito de Compras",
                        weight=ft.FontWeight.BOLD,
                        size=14,
                        color=PRIMARY_DARK,
                    ),
                    ft.Container(
                        content=self.cart_list,
                        height=150,
                        border=ft.border.all(1, ft.Colors.GREY_300),
                        border_radius=8,
                        padding=5,
                    ),
                    ft.Divider(height=10),
                    # Points Canje (compacto)
                    ft.Row(
                        [
                            self.use_points_checkbox,
                            self.points_input,
                            self.apply_points_btn,
                        ],
                        spacing=5,
                    ),
                    # Comprobante (compacto)
                    ft.Row([self.doc_type_dropdown]),
                    # --- Resumen de totales (compacto) ---
                    ft.Divider(height=10),
                    ft.Row(
                        [ft.Text("Subtotal:", size=13), self.subtotal_label],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [ft.Text("IGV (18%):", size=13), self.igv_label],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Text("TOTAL:", size=16, weight=ft.FontWeight.BOLD),
                            self.total_label,
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Container(height=5),
                    # --- Boton COBRAR grande y siempre visible ---
                    self.pay_btn,
                ],
                spacing=5,
            ),
        )

        return ft.Row(
            [
                left_side,
                right_side,
            ],
            spacing=15,
            expand=True,
        )

    def _render_products_grid(self):
        self.products_grid.controls.clear()

        # Populate Category filter dropdown
        cat_options = [ft.dropdown.Option("ALL", "Todas las categorías")]
        for c in self.categories:
            cat_options.append(ft.dropdown.Option(str(c["id_categoria"]), c["nombre"]))
        self.cat_filter.options = cat_options
        if not self.cat_filter.value:
            self.cat_filter.value = "ALL"

        query = self.prod_search.value.strip().lower() if self.prod_search.value else ""
        cat_val = self.cat_filter.value

        for p in self.products:
            # Filters
            if (
                query
                and query not in p["nombre"].lower()
                and query not in (p.get("codigo") or "").lower()
            ):
                continue
            if cat_val and cat_val != "ALL" and str(p.get("id_categoria")) != cat_val:
                continue

            stock = p.get("stock_actual", 0)
            price = float(p.get("precio") or 0.0)
            is_low_stock = stock <= p.get("stock_minimo", 2)
            stock_color = (
                ERROR if stock <= 0 else (WARNING if is_low_stock else TEXT_SECONDARY)
            )

            def make_add_handler(prod_data):
                return lambda e: self._add_to_cart(prod_data)

            self.products_grid.controls.append(
                ft.Container(
                    bgcolor=ft.Colors.WHITE,
                    border_radius=10,
                    padding=10,
                    shadow=ft.BoxShadow(
                        spread_radius=1,
                        blur_radius=5,
                        color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
                    ),
                    content=ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Icon(
                                        ft.Icons.SHOPPING_BAG_OUTLINED,
                                        color=PRIMARY,
                                        size=24,
                                    ),
                                    ft.Text(
                                        p.get("codigo") or "",
                                        size=10,
                                        color=TEXT_SECONDARY,
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.Text(
                                p["nombre"],
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY,
                                max_lines=2,
                                overflow=ft.TextOverflow.ELLIPSIS,
                                height=30,
                            ),
                            ft.Row(
                                [
                                    ft.Text(
                                        f"S/. {price:.2f}",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color=PRIMARY,
                                    ),
                                    ft.Text(
                                        f"Stock: {stock}",
                                        size=11,
                                        color=stock_color,
                                        weight=ft.FontWeight.W_600,
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.ElevatedButton(
                                "Agregar",
                                icon=ft.Icons.ADD,
                                disabled=stock <= 0,
                                style=ft.ButtonStyle(
                                    bgcolor=PRIMARY,
                                    color=ft.Colors.WHITE,
                                    shape=ft.RoundedRectangleBorder(radius=6),
                                    padding=ft.padding.all(5),
                                ),
                                on_click=make_add_handler(p),
                            ),
                        ],
                        spacing=5,
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )
        self.page.update()

    def _filter_products(self, e):
        self._render_products_grid()

    # --- CLIENT SEARCH & MODALS ---
    async def _on_client_search(self, e):
        query = (self.client_search_input.value or "").strip()
        if not query:
            return

        try:
            res = await api_client.get("/clientes/", params={"q": query, "limite": 5})
            items = res.get("items", [])

            if not items:
                self._show_toast(
                    "No se encontró ningún cliente con ese criterio.", WARNING
                )
            elif len(items) == 1:
                self._select_client(items[0])
            else:
                # Open dialog to pick
                self._open_select_client_dialog(items)
        except Exception as ex:
            self._show_toast(f"Error al buscar cliente: {str(ex)}", ERROR)

    def _select_client(self, client):
        self.selected_client = client
        nombre = f"{client['nombres']} {client.get('apellido_paterno') or ''} {client.get('apellido_materno') or ''}".strip()
        self.client_info_text.value = f"Cliente: {nombre}"
        self.client_points_text.value = (
            f"Puntos Disponibles: {client.get('puntos_actuales', 0)}"
        )

        self.use_points_checkbox.disabled = False
        self.points_input.disabled = not self.use_points_checkbox.value
        self.apply_points_btn.disabled = not self.use_points_checkbox.value

        # If client has RUC and invoice is selected, check RUC rules
        if client.get("tipo_documento") == "RUC":
            self.doc_type_dropdown.value = "FACTURA"
        else:
            self.doc_type_dropdown.value = "BOLETA"

        self.client_search_input.value = ""
        self._calculate_totals()
        self._clear_points_discount(None)
        self.page.update()

    def _clear_selected_client(self, e):
        self.selected_client = None
        self.client_info_text.value = "Cliente: Público General"
        self.client_points_text.value = ""
        self.use_points_checkbox.value = False
        self.use_points_checkbox.disabled = True
        self.points_input.value = "0"
        self.points_input.disabled = True
        self.apply_points_btn.disabled = True
        self.points_discount = 0.0
        self.points_to_use = 0
        self.doc_type_dropdown.value = "BOLETA"
        self._calculate_totals()
        self.page.update()

    def _open_select_client_dialog(self, clients):
        rows = []
        for c in clients:
            nombre = f"{c['nombres']} {c.get('apellido_paterno') or ''} {c.get('apellido_materno') or ''}".strip()

            def make_select_click(c_data):
                return lambda e: [
                    self._select_client(c_data),
                    self.page.close(self.sel_client_dlg),
                ]

            rows.append(
                ft.ListTile(
                    title=ft.Text(nombre),
                    subtitle=ft.Text(
                        f"{c['tipo_documento']}: {c['numero_documento']} | Puntos: {c.get('puntos_actuales', 0)}"
                    ),
                    trailing=ft.IconButton(
                        ft.Icons.CHECK,
                        icon_color=PRIMARY,
                        on_click=make_select_click(c),
                    ),
                )
            )

        self.sel_client_dlg = ft.AlertDialog(
            title=ft.Text("Seleccione un Cliente"),
            content=ft.Column(rows, scroll=ft.ScrollMode.AUTO, height=200, width=400),
            actions=[
                ft.TextButton(
                    "Cerrar", on_click=lambda e: self.page.close(self.sel_client_dlg)
                )
            ],
        )
        self.page.open(self.sel_client_dlg)

    def _open_quick_client_modal(self, e):
        # Quick creation form matching ClientesView dialog
        self.q_tipo_doc = ft.Dropdown(
            label="Tipo Documento",
            value="DNI",
            options=[ft.dropdown.Option("DNI"), ft.dropdown.Option("RUC")],
            width=120,
        )
        self.q_num_doc = ft.TextField(
            label="Número Documento", expand=True, border_color=PRIMARY
        )
        self.q_nombres = ft.TextField(label="Nombres / Razón Social", expand=True)
        self.q_ap_pat = ft.TextField(label="Apellido Paterno", expand=True)
        self.q_ap_mat = ft.TextField(label="Apellido Materno", expand=True)
        self.q_tel = ft.TextField(label="Teléfono", expand=True)
        self.q_email = ft.TextField(label="Email", expand=True)
        self.q_error = ft.Text("", color=ERROR, size=13)
        self.q_loading = ft.ProgressRing(
            width=20, height=20, visible=False, color=PRIMARY
        )

        async def run_consult(ev):
            doc = (self.q_num_doc.value or "").strip()
            dtype = self.q_tipo_doc.value
            if not doc:
                self.q_error.value = "Ingrese el documento primero"
                self.page.update()
                return

            self.q_loading.visible = True
            self.q_error.value = "Consultando en json.pe..."
            self.page.update()

            try:
                if dtype == "DNI":
                    path = f"/clientes/consultar-dni/{doc}"
                else:
                    path = f"/clientes/consultar-ruc/{doc}"

                res = await api_client.get(path)
                fuente = res.get("fuente")

                if fuente == "no_encontrado":
                    self.q_error.value = "Documento no encontrado. Ingrese manualmente."
                else:
                    self.q_error.value = f"¡Encontrado en {fuente.upper()}!"
                    if dtype == "DNI":
                        c_data = res.get("cliente") or {}
                        self.q_nombres.value = c_data.get("nombres") or ""
                        self.q_ap_pat.value = c_data.get("apellido_paterno") or ""
                        self.q_ap_mat.value = c_data.get("apellido_materno") or ""
                    else:
                        emp = res.get("empresa") or {}
                        self.q_nombres.value = emp.get("razon_social") or ""
            except Exception as ex:
                self.q_error.value = "Error al consultar json.pe"
            finally:
                self.q_loading.visible = False
                self.page.update()

        async def save_quick_client(ev):
            tipo = self.q_tipo_doc.value
            doc = (self.q_num_doc.value or "").strip()
            nomb = (self.q_nombres.value or "").strip()
            apat = (self.q_ap_pat.value or "").strip()
            amat = (self.q_ap_mat.value or "").strip()
            tel = (self.q_tel.value or "").strip() or None
            em = (self.q_email.value or "").strip() or None

            if not doc or not nomb:
                self.q_error.value = "Documento y Nombres son obligatorios"
                self.page.update()
                return

            payload = {
                "tipo_documento": tipo,
                "numero_documento": doc,
                "nombres": nomb,
                "apellido_paterno": apat,
                "apellido_materno": amat,
                "telefono": tel,
                "email": em,
            }
            try:
                # Save client
                new_client = await api_client.post("/clientes/", json=payload)
                self.page.close(self.quick_client_dlg)
                self._select_client(new_client)
                self._show_toast("Cliente registrado y seleccionado", SUCCESS)
            except Exception as ex:
                self.q_error.value = f"Error al guardar: {str(ex)}"
                self.page.update()

        self.quick_client_dlg = ft.AlertDialog(
            title=ft.Text("Registro Rápido de Cliente"),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            self.q_tipo_doc,
                            self.q_num_doc,
                            ft.IconButton(ft.Icons.SEARCH, on_click=run_consult),
                            self.q_loading,
                        ]
                    ),
                    self.q_nombres,
                    ft.Row([self.q_ap_pat, self.q_ap_mat]),
                    ft.Row([self.q_tel, self.q_email]),
                    self.q_error,
                ],
                spacing=10,
                width=480,
                height=350,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                ft.TextButton(
                    "Cancelar",
                    on_click=lambda e: self.page.close(self.quick_client_dlg),
                ),
                ft.ElevatedButton(
                    "Guardar y Seleccionar",
                    style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
                    on_click=save_quick_client,
                ),
            ],
        )
        self.page.open(self.quick_client_dlg)

    # --- CART LOGIC ---
    def _add_to_cart(self, prod):
        # check if in cart
        for item in self.cart_items:
            if item["id_producto"] == prod["id_producto"]:
                if item["cantidad"] + 1 <= prod["stock_actual"]:
                    item["cantidad"] += 1
                    self._render_cart()
                    return
                else:
                    self._show_toast("No hay suficiente stock en inventario.", WARNING)
                    return

        self.cart_items.append(
            {
                "id_producto": prod["id_producto"],
                "nombre": prod["nombre"],
                "precio_unitario": float(prod["precio"]),
                "cantidad": 1,
                "stock": prod["stock_actual"],
            }
        )
        self._render_cart()

    def _render_cart(self):
        self.cart_list.controls.clear()

        for item in self.cart_items:
            prod_id = item["id_producto"]

            def make_change_handler(p_id, increment):
                return lambda e: self._change_qty(p_id, increment)

            def make_delete_handler(p_id):
                return lambda e: self._delete_cart_item(p_id)

            self.cart_list.controls.append(
                ft.Container(
                    padding=5,
                    bgcolor=BACKGROUND,
                    border_radius=8,
                    content=ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(
                                        item["nombre"],
                                        size=12,
                                        weight=ft.FontWeight.W_600,
                                        color=TEXT_PRIMARY,
                                        overflow=ft.TextOverflow.ELLIPSIS,
                                        width=150,
                                        max_lines=1,
                                    ),
                                    ft.Text(
                                        f"S/. {item['precio_unitario']:.2f}",
                                        size=11,
                                        color=TEXT_SECONDARY,
                                    ),
                                ],
                                spacing=1,
                            ),
                            ft.Row(
                                [
                                    ft.IconButton(
                                        ft.Icons.REMOVE,
                                        icon_size=14,
                                        padding=0,
                                        on_click=make_change_handler(prod_id, False),
                                    ),
                                    ft.Text(
                                        str(item["cantidad"]),
                                        size=12,
                                        weight=ft.FontWeight.BOLD,
                                    ),
                                    ft.IconButton(
                                        ft.Icons.ADD,
                                        icon_size=14,
                                        padding=0,
                                        on_click=make_change_handler(prod_id, True),
                                    ),
                                ],
                                spacing=0,
                            ),
                            ft.Text(
                                f"S/. {item['precio_unitario'] * item['cantidad']:.2f}",
                                size=12,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY,
                            ),
                            ft.IconButton(
                                ft.Icons.DELETE_OUTLINE,
                                icon_color=ERROR,
                                icon_size=16,
                                padding=0,
                                on_click=make_delete_handler(prod_id),
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                )
            )
        self._calculate_totals()
        self.page.update()

    def _change_qty(self, prod_id, increment):
        for item in self.cart_items:
            if item["id_producto"] == prod_id:
                if increment:
                    if item["cantidad"] + 1 <= item["stock"]:
                        item["cantidad"] += 1
                    else:
                        self._show_toast(
                            "No hay suficiente stock en inventario.", WARNING
                        )
                else:
                    if item["cantidad"] > 1:
                        item["cantidad"] -= 1
                    else:
                        self.cart_items.remove(item)
                break
        self._render_cart()

    def _delete_cart_item(self, prod_id):
        self.cart_items = [
            item for item in self.cart_items if item["id_producto"] != prod_id
        ]
        self._render_cart()

    # --- POINTS CONVERT ---
    def _on_use_points_changed(self, e):
        self.points_input.disabled = not self.use_points_checkbox.value
        self.apply_points_btn.disabled = not self.use_points_checkbox.value
        if not self.use_points_checkbox.value:
            self.points_discount = 0.0
            self.points_to_use = 0
            self.points_input.value = "0"
            self._calculate_totals()
        self.page.update()

    def _clear_points_discount(self, e):
        # Reset if they change points input to force revalidation
        self.points_discount = 0.0
        self.points_to_use = 0
        self._calculate_totals()

    async def _on_apply_points(self, e):
        if not self.selected_client:
            return

        pts_str = (self.points_input.value or "").strip()
        try:
            pts = int(pts_str)
            if pts <= 0:
                raise ValueError()
        except ValueError:
            self._show_toast("Puntos a usar debe ser un entero positivo.", WARNING)
            return

        if pts > self.selected_client.get("puntos_actuales", 0):
            self._show_toast(
                "El cliente no tiene suficientes puntos disponibles.", WARNING
            )
            return

        # Calcular el maximo descuento/puntos permitidos en base al total de venta
        _, subtotal, igv, _ = self._compute_totals()
        total_antes = subtotal + igv

        descuento_solicitado = pts * self.points_rate
        if descuento_solicitado > total_antes:
            max_pts = int(total_antes / self.points_rate) if self.points_rate > 0 else 0
            self._show_toast(
                f"El descuento no puede superar el total (S/. {total_antes:.2f}). Máximo permitido: {max_pts} pts.",
                WARNING
            )
            return

        self.apply_points_btn.disabled = True
        self.page.update()

        try:
            self.points_discount = descuento_solicitado
            self.points_to_use = pts
            self._show_toast(
                f"Canje aplicado: Descuento de S/. {self.points_discount:.2f}", SUCCESS
            )
            self._calculate_totals()
        except Exception:
            self._show_toast("Error al simular canje de puntos.", ERROR)
        finally:
            self.apply_points_btn.disabled = False
            self.page.update()

    def _on_doc_type_changed(self, e):
        # If client is not selected but Factura is selected, prompt for client
        if self.doc_type_dropdown.value == "FACTURA":
            if (
                not self.selected_client
                or self.selected_client.get("tipo_documento") != "RUC"
            ):
                self._show_toast(
                    "La Factura requiere registrar o seleccionar un cliente con RUC.",
                    WARNING,
                )
        self.page.update()

    # --- TOTALLING & PAYMENTS ---
    def _calculate_totals(self):
        total, subtotal, igv, net_subtotal = self._compute_totals()

        self.subtotal_label.value = f"S/. {subtotal:.2f}"
        self.discount_label.value = f"S/. {self.points_discount:.2f}"
        self.igv_label.value = f"S/. {igv:.2f}"
        self.total_label.value = f"S/. {total:.2f}"

        # calculate payment summaries
        total_paid = sum(p["monto"] for p in self.payments)
        pending = max(0.0, total - total_paid)
        change = 0.0

        # handles cash change if only cash pays or cash overflows total
        if total_paid > total:
            cash_paid = sum(
                p["monto"] for p in self.payments if p["tipo_pago"] == "EFECTIVO"
            )
            if cash_paid > 0:
                change = total_paid - total

        self.total_paid_label.value = f"S/. {total_paid:.2f}"
        self.pending_label.value = f"S/. {pending:.2f}"
        self.change_label.value = f"S/. {change:.2f}"

        # El boton lateral COBRAR solo abre el modal; su color indica si hay carrito.
        if not self._submitting:
            if self.cart_items and app_state.turno_abierto:
                self.pay_btn.style = ft.ButtonStyle(
                    bgcolor=SUCCESS, color=ft.Colors.WHITE,
                    text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD),
                    shape=ft.RoundedRectangleBorder(radius=10),
                )
                self.pay_btn.text = f"COBRAR  S/. {total:.2f}"
            else:
                self.pay_btn.style = ft.ButtonStyle(
                    bgcolor=ft.Colors.GREY_400, color=ft.Colors.WHITE,
                    text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD),
                    shape=ft.RoundedRectangleBorder(radius=10),
                )
                self.pay_btn.text = "COBRAR"
        self.page.update()

    def _on_add_payment(self, e):
        from app.widgets.forms import validate_money, mark_field_error, clear_field

        ptype = self.payment_type.value or "EFECTIVO"
        op_num = (self.payment_op_num.value or "").strip() or None

        # Validacion visual del monto
        amt, err = validate_money(self.payment_amount.value or "", "El monto")
        if err:
            mark_field_error(self.payment_amount, err)
            self.page.update()
            return
        clear_field(self.payment_amount)

        # Validacion: medios digitales requieren Nro. de Operacion (evita fraude/desorden)
        DIGITAL_METHODS = ("YAPE", "PLIN", "TRANSFERENCIA")
        if ptype in DIGITAL_METHODS and not op_num:
            mark_field_error(
                self.payment_op_num,
                f"El Nro. de Operacion es obligatorio para pagos con {ptype}.",
            )
            self.page.update()
            return
        clear_field(self.payment_op_num)

        # Totales actuales
        total, _, _, _ = self._compute_totals()
        total_paid = sum(p["monto"] for p in self.payments)
        pending = max(0.0, total - total_paid)

        # Solo EFECTIVO puede superar el total (para dar vuelto).
        if ptype != "EFECTIVO" and amt > pending + 0.001:
            mark_field_error(
                self.payment_amount,
                f"El pago con {ptype} no puede exceder el saldo pendiente (S/. {pending:.2f}).",
            )
            self._show_toast(
                f"Solo EFECTIVO puede superar el total. Saldo pendiente: S/. {pending:.2f}.",
                WARNING,
            )
            self.page.update()
            return

        self.payments.append(
            {"tipo_pago": ptype, "monto": amt, "numero_operacion": op_num}
        )
        self.payment_amount.value = ""
        self.payment_op_num.value = ""
        self._render_payments()

    # --- AUTOMATIZACION DEL FLUJO DE PAGO ---

    def _compute_totals(self):
        """Calcula (total, subtotal, igv, net_subtotal) en base al carrito actual."""
        subtotal = sum(item["precio_unitario"] * item["cantidad"] for item in self.cart_items)
        igv = subtotal * 0.18
        total_antes_descuento = subtotal + igv
        total = max(0.0, total_antes_descuento - self.points_discount)
        net_subtotal = max(0.0, subtotal - self.points_discount)
        return total, subtotal, igv, net_subtotal

    def _on_payment_type_changed(self, e):
        """Muestra/oculta los atajos de efectivo segun el metodo elegido."""
        is_cash = self.payment_type.value == "EFECTIVO"
        self.quick_20_btn.visible = is_cash
        self.quick_50_btn.visible = is_cash
        self.quick_100_btn.visible = is_cash
        # Para medios digitales, enfocar el Nro Operacion y pre-llenar el monto exacto.
        if not is_cash:
            self._fill_exact_amount(None)
        self.page.update()

    def _on_payment_amount_change(self, e):
        """Limpia el borde rojo de error mientras el cajero corrige el monto."""
        from app.widgets.forms import clear_field
        clear_field(self.payment_amount)

    def _set_payment_amount(self, amount: float):
        """Atajo: pone un monto fijo (S/20, S/50, S/100) en el campo de pago."""
        self.payment_amount.value = f"{amount:.2f}"
        from app.widgets.forms import clear_field
        clear_field(self.payment_amount)
        self.page.update()

    def _fill_exact_amount(self, e):
        """Rellena el monto del pago con el saldo exacto pendiente (cero tipeo)."""
        from app.widgets.forms import clear_field
        total, _, _, _ = self._compute_totals()
        total_paid = sum(p["monto"] for p in self.payments)
        pending = max(0.0, total - total_paid)
        self.payment_amount.value = f"{pending:.2f}"
        clear_field(self.payment_amount)
        self.page.update()

    def _delete_payment(self, index):
        self.payments.pop(index)
        self._render_payments()

    def _render_payments(self):
        self.payments_column.controls.clear()
        for i, p in enumerate(self.payments):
            op_str = f" (Op: {p['numero_operacion']})" if p["numero_operacion"] else ""

            def make_delete_click(idx):
                return lambda e: self._delete_payment(idx)

            self.payments_column.controls.append(
                ft.Row(
                    [
                        ft.Icon(ft.Icons.MONETIZATION_ON, size=16, color=PRIMARY),
                        ft.Text(
                            f"{p['tipo_pago']}: S/. {p['monto']:.2f}{op_str}", size=12
                        ),
                        ft.IconButton(
                            ft.Icons.DELETE_OUTLINE,
                            icon_color=ERROR,
                            icon_size=14,
                            padding=0,
                            on_click=make_delete_click(i),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            )
        self._calculate_totals()

    # ======================= MODAL DE COBRO =======================
    # Pantalla dedicada para cobrar: se abre al tocar COBRAR y centraliza
    # todo el flujo de pagos de forma clara y a prueba de errores.

    def _open_checkout_modal(self, e=None):
        """Abre el modal de cobro con el estado actual del carrito."""
        # Validaciones previas a abrir el modal
        if not self.cart_items:
            self._show_toast("El carrito esta vacio. Agregue productos primero.", WARNING)
            return
        if not app_state.turno_abierto:
            self._show_toast(
                "No hay turno de caja abierto. Abra un turno en el modulo Caja.",
                ERROR,
            )
            return

        self._build_checkout_modal()
        self._refresh_checkout_modal_state()
        self.page.open(self.checkout_dlg)

    def _build_checkout_modal(self):
        """Construye (o reconstruye) el modal de cobro con controles propios."""
        total, subtotal, igv, net = self._compute_totals()

        # --- Controles propios del modal (independientes del panel lateral) ---
        self.ck_method = ft.Dropdown(
            label="Método de pago",
            value="EFECTIVO",
            width=160,
            options=[
                ft.dropdown.Option("EFECTIVO"),
                ft.dropdown.Option("YAPE"),
                ft.dropdown.Option("PLIN"),
                ft.dropdown.Option("TRANSFERENCIA"),
            ],
            on_change=self._on_ck_method_change,
            text_size=14,
        )
        self.ck_amount = ft.TextField(
            label="Monto a pagar (S/.)",
            value=f"{total:.2f}",
            width=180,
            keyboard_type=ft.KeyboardType.NUMBER,
            text_size=16,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            on_change=self._on_ck_amount_change,
        )
        # Botones de accion rapida para el monto
        self.ck_exact_btn = ft.ElevatedButton(
            "Saldo Exacto",
            icon=ft.Icons.TASK_ALT,
            on_click=self._ck_fill_exact,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
        )
        self.ck_op_num = ft.TextField(
            label="Nro. Operación",
            width=180,
            hint_text="Requerido para Yape/Plin/Transferencia",
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            visible=False,
        )
        # Botones de denominaciones rapidas (efectivo)
        self.ck_cash_grid = ft.Row(
            [
                ft.ElevatedButton(
                    "S/ 20", on_click=lambda e: self._ck_set_amount(20),
                    style=ft.ButtonStyle(bgcolor=ft.Colors.GREY_200),
                    expand=True,
                ),
                ft.ElevatedButton(
                    "S/ 50", on_click=lambda e: self._ck_set_amount(50),
                    style=ft.ButtonStyle(bgcolor=ft.Colors.GREY_200),
                    expand=True,
                ),
                ft.ElevatedButton(
                    "S/ 100", on_click=lambda e: self._ck_set_amount(100),
                    style=ft.ButtonStyle(bgcolor=ft.Colors.GREY_200),
                    expand=True,
                ),
                ft.ElevatedButton(
                    "S/ 150", on_click=lambda e: self._ck_set_amount(150),
                    style=ft.ButtonStyle(bgcolor=ft.Colors.GREY_200),
                    expand=True,
                ),
            ],
            spacing=5,
        )

        # Boton AGREGAR PAGO (grande y obvio)
        self.ck_add_payment_btn = ft.ElevatedButton(
            "AGREGAR PAGO",
            icon=ft.Icons.ADD_CIRCLE,
            height=48,
            style=ft.ButtonStyle(
                bgcolor=PRIMARY, color=ft.Colors.WHITE,
                text_style=ft.TextStyle(size=15, weight=ft.FontWeight.BOLD),
                shape=ft.RoundedRectangleBorder(radius=8),
            ),
            on_click=lambda e: self.page.run_task(self._ck_add_payment, e),
        )

        # Lista de pagos registrados
        self.ck_payments_list = ft.Column(spacing=6, scroll=ft.ScrollMode.AUTO, height=140)

        # Etiquetas de totales dentro del modal
        self.ck_total_label = ft.Text(f"S/. {total:.2f}", size=26, weight=ft.FontWeight.BOLD, color=PRIMARY)
        self.ck_paid_label = ft.Text("S/. 0.00", size=18, weight=ft.FontWeight.BOLD)
        self.ck_pending_label = ft.Text(f"S/. {total:.2f}", size=18, weight=ft.FontWeight.BOLD, color=ERROR)
        self.ck_change_label = ft.Text("S/. 0.00", size=16, color=SUCCESS)

        self.ck_error = ft.Text("", color=ERROR, size=13)

        # Boton CONFIRMAR VENTA (grande)
        self.ck_confirm_btn = ft.ElevatedButton(
            "CONFIRMAR PAGO Y FACTURAR",
            icon=ft.Icons.CHECK_CIRCLE,
            height=56,
            style=ft.ButtonStyle(
                bgcolor=ft.Colors.GREY_400,
                color=ft.Colors.WHITE,
                text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD),
                shape=ft.RoundedRectangleBorder(radius=10),
            ),
            on_click=lambda e: self.page.run_task(self._on_submit_sale, e),
        )

        # --- Layout del modal ---
        left_panel = ft.Container(
            expand=True,
            bgcolor=ft.Colors.WHITE,
            border_radius=10,
            padding=20,
            content=ft.Column(
                [
                    ft.Text("REGISTRAR PAGO", size=18, weight=ft.FontWeight.BOLD, color=PRIMARY_DARK),
                    ft.Divider(height=5),
                    ft.Text("Método de pago", size=13, color=TEXT_SECONDARY),
                    self.ck_method,
                    ft.Container(height=5),
                    ft.Text("Monto", size=13, color=TEXT_SECONDARY),
                    ft.Row([self.ck_amount, self.ck_exact_btn], spacing=8),
                    self.ck_cash_grid,
                    self.ck_op_num,
                    self.ck_add_payment_btn,
                    self.ck_error,
                ],
                spacing=8,
            ),
        )

        right_panel = ft.Container(
            expand=True,
            bgcolor=SURFACE,
            border_radius=10,
            padding=20,
            content=ft.Column(
                [
                    ft.Text("RESUMEN", size=18, weight=ft.FontWeight.BOLD, color=PRIMARY_DARK),
                    ft.Divider(height=5),
                    ft.Row(
                        [ft.Text("TOTAL A PAGAR:", size=14), self.ck_total_label],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [ft.Text("Total Pagado:", size=13), self.ck_paid_label],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [ft.Text("Pendiente:", size=13), self.ck_pending_label],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [ft.Text("Vuelto:", size=13), self.ck_change_label],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(height=5),
                    ft.Text("Pagos registrados:", size=14, weight=ft.FontWeight.BOLD, color=PRIMARY_DARK),
                    self.ck_payments_list,
                ],
                spacing=8,
            ),
        )

        content = ft.Row(
            [left_panel, right_panel],
            spacing=15,
            width=820,
            height=500,
        )

        self.checkout_dlg = ft.AlertDialog(
            modal=True,
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.POINT_OF_SALE, color=PRIMARY),
                    ft.Text("Cobro de Venta", size=22, weight=ft.FontWeight.BOLD),
                ],
                spacing=10,
            ),
            content=content,
            actions=[
                ft.TextButton(
                    "Cancelar",
                    icon=ft.Icons.CLOSE,
                    on_click=lambda e: self.page.close(self.checkout_dlg),
                ),
                self.ck_confirm_btn,
            ],
            actions_alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )

    def _refresh_checkout_modal_state(self):
        """Recalcula y repinta totales, lista de pagos y estado del boton confirmar."""
        total, _, _, _ = self._compute_totals()
        total_paid = sum(p["monto"] for p in self.payments)
        pending = max(0.0, total - total_paid)
        change = max(0.0, total_paid - total)

        self.ck_total_label.value = f"S/. {total:.2f}"
        self.ck_paid_label.value = f"S/. {total_paid:.2f}"
        self.ck_pending_label.value = f"S/. {pending:.2f}"
        self.ck_pending_label.color = ERROR if pending > 0.01 else SUCCESS
        self.ck_change_label.value = f"S/. {change:.2f}"

        # Refrescar lista de pagos
        self.ck_payments_list.controls.clear()
        if not self.payments:
            self.ck_payments_list.controls.append(
                ft.Container(
                    content=ft.Text("No hay pagos registrados aún.", color=TEXT_SECONDARY, size=13, italic=True),
                    padding=10, alignment=ft.alignment.center,
                )
            )
        else:
            for i, p in enumerate(self.payments):
                op = f"  (Op: {p['numero_operacion']})" if p["numero_operacion"] else ""
                icon = ft.Icons.PAYMENTS if p["tipo_pago"] == "EFECTIVO" else ft.Icons.PHONE_ANDROID

                def make_del(idx):
                    return lambda e: self._ck_delete_payment(idx)

                self.ck_payments_list.controls.append(
                    ft.Container(
                        bgcolor=ft.Colors.GREY_100,
                        border_radius=8,
                        padding=ft.padding.symmetric(horizontal=12, vertical=8),
                        content=ft.Row(
                            [
                                ft.Icon(icon, color=PRIMARY, size=20),
                                ft.Text(f"{p['tipo_pago']}", size=14, weight=ft.FontWeight.BOLD),
                                ft.Text(f"S/. {p['monto']:.2f}{op}", size=14),
                                ft.IconButton(
                                    ft.Icons.DELETE_OUTLINE,
                                    icon_color=ERROR, icon_size=18,
                                    on_click=make_del(i),
                                    tooltip="Quitar pago",
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        ),
                    )
                )

        # Estado del boton CONFIRMAR
        ready = pending <= 0.01 and len(self.payments) > 0
        if ready:
            self.ck_confirm_btn.style = ft.ButtonStyle(
                bgcolor=SUCCESS, color=ft.Colors.WHITE,
                text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD),
                shape=ft.RoundedRectangleBorder(radius=10),
            )
            self.ck_confirm_btn.text = "CONFIRMAR PAGO Y FACTURAR  ✓"
        else:
            self.ck_confirm_btn.style = ft.ButtonStyle(
                bgcolor=ft.Colors.GREY_400, color=ft.Colors.WHITE,
                text_style=ft.TextStyle(size=18, weight=ft.FontWeight.BOLD),
                shape=ft.RoundedRectangleBorder(radius=10),
            )
            self.ck_confirm_btn.text = "CONFIRMAR PAGO Y FACTURAR"

        # Actualizar monto sugerido si no hay pagos aun (pre-llenar con el total)
        if not self.payments:
            self.ck_amount.value = f"{total:.2f}"

        try:
            self.page.update()
        except Exception:
            pass

    # --- Handlers del modal de cobro ---

    def _on_ck_method_change(self, e):
        is_cash = self.ck_method.value == "EFECTIVO"
        self.ck_cash_grid.visible = is_cash
        self.ck_op_num.visible = not is_cash
        # Para metodos digitales, forzar el monto exacto
        if not is_cash:
            self._ck_fill_exact(None)
        self.page.update()

    def _on_ck_amount_change(self, e):
        from app.widgets.forms import clear_field
        clear_field(self.ck_amount)

    def _ck_set_amount(self, amount):
        self.ck_amount.value = f"{amount:.2f}"
        from app.widgets.forms import clear_field
        clear_field(self.ck_amount)
        self.page.update()

    def _ck_fill_exact(self, e):
        """Rellena el monto con el saldo pendiente exacto."""
        from app.widgets.forms import clear_field
        total, _, _, _ = self._compute_totals()
        total_paid = sum(p["monto"] for p in self.payments)
        pending = max(0.0, total - total_paid)
        self.ck_amount.value = f"{pending:.2f}"
        clear_field(self.ck_amount)
        self.page.update()

    def _ck_delete_payment(self, index):
        if 0 <= index < len(self.payments):
            self.payments.pop(index)
            self._refresh_checkout_modal_state()

    async def _ck_add_payment(self, e):
        from app.widgets.forms import validate_money, mark_field_error, clear_field

        self.ck_error.value = ""
        ptype = self.ck_method.value or "EFECTIVO"
        op_num = (self.ck_op_num.value or "").strip() or None

        # Validar monto
        amt, err = validate_money(self.ck_amount.value or "", "El monto")
        if err:
            mark_field_error(self.ck_amount, err)
            self.page.update()
            return
        clear_field(self.ck_amount)

        # Medios digitales requieren Nro. Operacion
        DIGITAL = ("YAPE", "PLIN", "TRANSFERENCIA")
        if ptype in DIGITAL and not op_num:
            mark_field_error(
                self.ck_op_num,
                f"El Nro. de Operación es obligatorio para {ptype}.",
            )
            self.page.update()
            return
        clear_field(self.ck_op_num)

        # Validar contra saldo pendiente
        total, _, _, _ = self._compute_totals()
        total_paid = sum(p["monto"] for p in self.payments)
        pending = max(0.0, total - total_paid)
        if ptype != "EFECTIVO" and amt > pending + 0.001:
            mark_field_error(
                self.ck_amount,
                f"Los pagos digitales no pueden exceder el saldo (S/. {pending:.2f}).",
            )
            self.page.update()
            return

        # Agregar
        self.payments.append({"tipo_pago": ptype, "monto": amt, "numero_operacion": op_num})
        self.ck_op_num.value = ""
        # Sincronizar con la lista vieja del panel lateral
        if hasattr(self, "payments_column"):
            self._render_payments()
        self._refresh_checkout_modal_state()

    # --- SUBMIT SALE ---
    async def _on_submit_sale(self, e):
        # Proteccion total: nada debe tragar el click sin feedback.
        try:
            if self._submitting:
                self._show_toast("Procesando venta anterior, espere un momento...", WARNING)
                return

            # === VALIDACIONES PREVIAS (cada caso con su mensaje claro) ===
            if not self.cart_items:
                self._show_toast("El carrito esta vacio. Agregue productos para vender.", WARNING)
                return
            if not app_state.turno_abierto:
                self._show_toast(
                    "No hay turno de caja abierto. Abra un turno en el modulo Caja antes de vender.",
                    ERROR,
                )
                return

            # Validar que el pago cubra el total
            total, _, _, _ = self._compute_totals()
            total_paid = sum(p["monto"] for p in self.payments)
            if total_paid < total - 0.01:
                faltante = total - total_paid
                if total_paid == 0:
                    self._show_toast(
                        f"No ha registrado ningun pago. Total a pagar: S/. {total:.2f}. Use el boton AGREGAR PAGO.",
                        ERROR,
                    )
                else:
                    self._show_toast(
                        f"Falta cubrir el total. Pagado S/. {total_paid:.2f} de S/. {total:.2f}. Faltan S/. {faltante:.2f}.",
                        ERROR,
                    )
                return

            # Validacion de comprobante
            doc_type = self.doc_type_dropdown.value
            if doc_type == "FACTURA":
                if (
                    not self.selected_client
                    or self.selected_client.get("tipo_documento") != "RUC"
                ):
                    self._show_toast(
                        "Para emitir FACTURA es obligatorio seleccionar un cliente con RUC.",
                        ERROR,
                    )
                    return

            client_id = (
                self.selected_client["id_cliente"]
                if self.selected_client
                else self.default_client_id
            )
            if not client_id:
                self._show_toast(
                    "No hay un cliente para esta venta. Seleccione uno o registre el cliente 'Público General'.",
                    ERROR,
                )
                return

            # Convertir carrito a detalles
            detalles = []
            for item in self.cart_items:
                detalles.append(
                    {
                        "id_producto": item["id_producto"],
                        "cantidad": item["cantidad"],
                        "precio_unitario": item["precio_unitario"],
                    }
                )

            # Metodos de pago
            metodos_pago = []
            for p in self.payments:
                mp = {"tipo_pago": p["tipo_pago"], "monto": p["monto"]}
                if p["numero_operacion"]:
                    mp["numero_operacion"] = p["numero_operacion"]
                metodos_pago.append(mp)

            payload = {
                "id_cliente": client_id,
                "tipo_entrega": "TIENDA",
                "detalles": detalles,
                "metodos_pago": metodos_pago,
                "tipo_documento": doc_type,
                "usar_puntos": self.points_to_use,
            }

            # === ENVIO ===
            self._submitting = True
            self.ck_confirm_btn.disabled = True
            self.ck_confirm_btn.text = "Procesando pago..."
            self.page.update()

            try:
                sale_resp = await api_client.post("/ventas", json=payload)
                self._show_toast("¡Venta completada exitosamente!", SUCCESS)

                # Cerrar el modal de cobro antes de mostrar el ticket
                if hasattr(self, "checkout_dlg"):
                    try:
                        self.page.close(self.checkout_dlg)
                    except Exception:
                        pass

                self._show_receipt_ticket(sale_resp)

                self.cart_items.clear()
                self.payments.clear()
                self._clear_selected_client(None)
                self._render_cart()
                self._render_payments()
                await self._load_products()
                await self._check_turno()
            except APIError as ex:
                self._show_toast(f"Error al facturar: {ex.message}", ERROR)
                await self._load_products()
            except Exception as ex:
                import traceback
                traceback.print_exc()
                self._show_toast(f"Error al procesar la venta: {ex}", ERROR)
            finally:
                self._submitting = False
                if hasattr(self, "ck_confirm_btn"):
                    self.ck_confirm_btn.disabled = False
                    self.ck_confirm_btn.text = "CONFIRMAR PAGO Y FACTURAR"
                self.page.update()

        except Exception as ex:
            # Red de seguridad: si algo inesperado falla, igual damos feedback.
            import traceback
            traceback.print_exc()
            self._show_toast(f"Error inesperado: {ex}", ERROR)
            self._submitting = False
            if hasattr(self, "ck_confirm_btn"):
                self.ck_confirm_btn.disabled = False
                self.ck_confirm_btn.text = "CONFIRMAR PAGO Y FACTURAR"
            try:
                self.page.update()
            except Exception:
                pass

    def _show_receipt_ticket(self, sale):
        doc = sale.get("documento") or {}
        num_doc = f"{doc.get('numero_serie', 'B001')}-{doc.get('numero_correlativo', '00000000')}"

        # Details list
        items_rows = []
        for det in sale.get("detalles", []):
            items_rows.append(
                ft.Row(
                    [
                        ft.Text(
                            f"{det.get('cantidad', 1)}x {det.get('producto')}",
                            size=11,
                            expand=True,
                        ),
                        ft.Text(
                            format_money(det.get('precio_unitario')),
                            size=11,
                            width=70,
                            text_align=ft.TextAlign.RIGHT,
                        ),
                        ft.Text(
                            format_money(det.get('subtotal')),
                            size=11,
                            width=70,
                            text_align=ft.TextAlign.RIGHT,
                        ),
                    ]
                )
            )

        pay_rows = []
        for p in sale.get("metodos_pago", []):
            pay_rows.append(
                ft.Row(
                    [
                        ft.Text(f"{p['tipo_pago']}:", size=11),
                        ft.Text(format_money(p.get('monto')), size=11),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                )
            )

        ticket_content = ft.Column(
            [
                ft.Text(
                    "MITRUFELY POS",
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER,
                    width=320,
                ),
                ft.Text(
                    "Boleta de Venta Electrónica"
                    if doc.get("tipo_documento") == "BOLETA"
                    else "Factura de Venta Electrónica",
                    size=12,
                    text_align=ft.TextAlign.CENTER,
                    width=320,
                ),
                ft.Text(
                    num_doc,
                    size=13,
                    weight=ft.FontWeight.BOLD,
                    text_align=ft.TextAlign.CENTER,
                    width=320,
                ),
                ft.Divider(height=10),
                ft.Text(
                    f"Fecha: {sale.get('fecha_venta', '')[:19].replace('T', ' ')}",
                    size=11,
                ),
                ft.Text(f"Cajero: {sale.get('cajero', '')}", size=11),
                ft.Text(f"Cliente: {sale.get('cliente', '')}", size=11),
                ft.Divider(height=10),
                ft.Column(items_rows, spacing=4),
                ft.Divider(height=10),
                ft.Row(
                    [
                        ft.Text("Subtotal:", size=11),
                        ft.Text(
                            format_money(sale.get('subtotal_productos')), size=11
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [
                        ft.Text("Descuento Canje:", size=11),
                        ft.Text(
                            format_money(safe_float(sale.get('subtotal_productos')) + safe_float(sale.get('total_igv')) - safe_float(sale.get('total'))),
                            size=11,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [
                        ft.Text("IGV (18%):", size=11),
                        ft.Text(format_money(sale.get('total_igv')), size=11),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [
                        ft.Text("TOTAL:", size=13, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            format_money(sale.get('total')),
                            size=13,
                            weight=ft.FontWeight.BOLD,
                            color=PRIMARY,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Divider(height=10),
                ft.Text("MÉTODOS DE PAGO:", size=11, weight=ft.FontWeight.BOLD),
                ft.Column(pay_rows, spacing=2),
                ft.Divider(height=10),
                ft.Text(
                    f"Puntos Ganados en esta venta: {sale.get('puntos_ganados', 0)}",
                    size=12,
                    color=PRIMARY,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text(
                    "¡Gracias por su compra!",
                    text_align=ft.TextAlign.CENTER,
                    size=11,
                    width=320,
                ),
            ],
            spacing=5,
            width=320,
            scroll=ft.ScrollMode.AUTO,
        )

        ticket_dlg = ft.AlertDialog(
            title=ft.Text("Comprobante de Pago"),
            content=ticket_content,
            actions=[
                ft.TextButton("Cerrar", on_click=lambda e: self.page.close(ticket_dlg))
            ],
        )
        self.page.open(ticket_dlg)

    # --- SALES HISTORY ---
    def _build_history_tab(self):
        self.hist_picker_from = ft.DatePicker(
            on_change=self._on_hist_date_from_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        )
        self.hist_picker_to = ft.DatePicker(
            on_change=self._on_hist_date_to_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now(),
        )
        self.page.overlay.append(self.hist_picker_from)
        self.page.overlay.append(self.hist_picker_to)

        self.hist_date_from = ft.TextField(
            label="Desde",
            value=datetime.date.today().replace(day=1).isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.hist_picker_from),
            col={"xs": 6, "sm": 3, "md": 2},
        )
        self.hist_date_to = ft.TextField(
            label="Hasta",
            value=datetime.date.today().isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.hist_picker_to),
            col={"xs": 6, "sm": 3, "md": 2},
        )
        self.hist_cajero = ft.TextField(
            label="ID Cajero",
            border_color=PRIMARY,
            col={"xs": 12, "sm": 4, "md": 2},
        )
        self.hist_estado = ft.Dropdown(
            label="Estado",
            value="ALL",
            options=[
                ft.dropdown.Option("ALL", "Todos"),
                ft.dropdown.Option("PAGADO"),
                ft.dropdown.Option("ANULADO"),
            ],
            border_color=PRIMARY,
            col={"xs": 12, "sm": 4, "md": 2},
        )
        self.hist_search_btn = ft.ElevatedButton(
            "Filtrar",
            icon=ft.Icons.FILTER_ALT,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=self._on_filter_sales,
            height=48,
            col={"xs": 12, "sm": 4, "md": 2},
        )

        self.sales_table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=50,
            expand=True,
        )

        self.hist_prev_btn = ft.IconButton(
            ft.Icons.ARROW_BACK, on_click=self._prev_sales_page
        )
        self.hist_next_btn = ft.IconButton(
            ft.Icons.ARROW_FORWARD, on_click=self._next_sales_page
        )
        self.hist_page_indicator = ft.Text("Página 1", size=13, color=TEXT_SECONDARY)

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Container(
                    content=ft.ResponsiveRow(
                        [
                            self.hist_date_from,
                            self.hist_date_to,
                            self.hist_cajero,
                            self.hist_estado,
                            self.hist_search_btn,
                        ],
                        spacing=10, run_spacing=10,
                    ),
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=15,
                    shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.02, ft.Colors.BLACK)),
                ),
                ft.Container(height=10),
                ft.Container(
                    content=self.sales_table_container,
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
                ft.Row(
                    [
                        self.hist_prev_btn,
                        self.hist_page_indicator,
                        self.hist_next_btn,
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=10,
                ),
            ],
            expand=True,
        )

    async def _load_sales(self):
        self.sales_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        params = {
            "pagina": self.sales_page,
            "limite": self.sales_limit,
        }

        f_from = (self.hist_date_from.value or "").strip()
        f_to = (self.hist_date_to.value or "").strip()
        cajero_id = (self.hist_cajero.value or "").strip()
        estado = self.hist_estado.value

        if f_from:
            params["fecha_desde"] = f_from
        if f_to:
            params["fecha_hasta"] = f_to
        if cajero_id:
            try:
                params["id_cajero"] = int(cajero_id)
            except ValueError:
                pass
        if estado and estado != "ALL":
            params["estado"] = estado

        try:
            res = await api_client.get("/ventas", params=params)
            self.sales = res.get("items", [])
            self.total_sales = res.get("total", 0)

            if not self.sales:
                self.sales_table_container.content = ft.Column(
                    [
                        ft.Icon(
                            ft.Icons.HISTORY_TOGGLE_OFF, size=48, color=TEXT_SECONDARY
                        ),
                        ft.Text(
                            "No se encontraron ventas para los filtros seleccionados.",
                            color=TEXT_SECONDARY,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for s in self.sales:
                    # state colors
                    st = s.get("estado", "PAGADO")
                    st_color = SUCCESS if st == "PAGADO" else ERROR
                    f_venta = s.get("fecha_venta", "")[:16].replace("T", " ")

                    def make_detail_handler(sale_data):
                        return lambda e: self.page.run_task(
                            self._view_sale_details, sale_data["id_venta"]
                        )

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"#{s['id_venta']}")),
                                ft.DataCell(
                                    ft.Text(s.get("cliente") or "Público General")
                                ),
                                ft.DataCell(ft.Text(s.get("cajero") or "-")),
                                ft.DataCell(ft.Text(format_money(s.get('total')))),
                                ft.DataCell(ft.Text(f_venta)),
                                ft.DataCell(
                                    ft.Text(
                                        st, color=st_color, weight=ft.FontWeight.BOLD
                                    )
                                ),
                                ft.DataCell(
                                    ft.IconButton(
                                        ft.Icons.VISIBILITY,
                                        icon_color=PRIMARY,
                                        on_click=make_detail_handler(s),
                                        tooltip="Ver Detalles",
                                    )
                                ),
                            ]
                        )
                    )

                self.sales_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=[
                                        ft.DataColumn(ft.Text("Venta")),
                                        ft.DataColumn(ft.Text("Cliente")),
                                        ft.DataColumn(ft.Text("Cajero")),
                                        ft.DataColumn(ft.Text("Total")),
                                        ft.DataColumn(ft.Text("Fecha/Hora")),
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
                self.sales_table_container.alignment = ft.alignment.top_left

            # update pagination
            total_pages = max(
                1, (self.total_sales + self.sales_limit - 1) // self.sales_limit
            )
            self.hist_page_indicator.value = (
                f"Página {self.sales_page} de {total_pages} (Total: {self.total_sales})"
            )
            self.hist_prev_btn.disabled = self.sales_page <= 1
            self.hist_next_btn.disabled = self.sales_page >= total_pages

        except Exception as ex:
            self.sales_table_container.content = ft.Column(
                [
                    ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=ERROR),
                    ft.Text(f"Error al cargar ventas: {str(ex)}", color=ERROR),
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            )
        self.page.update()

    async def _on_filter_sales(self, e):
        self.sales_page = 1
        await self._load_sales()

    async def _prev_sales_page(self, e):
        if self.sales_page > 1:
            self.sales_page -= 1
            await self._load_sales()

    async def _next_sales_page(self, e):
        total_pages = (self.total_sales + self.sales_limit - 1) // self.sales_limit
        if self.sales_page < total_pages:
            self.sales_page += 1
            await self._load_sales()

    async def _view_sale_details(self, sale_id):
        # Fetch detailed sale
        try:
            sale_det = await api_client.get(f"/ventas/{sale_id}")
            self.selected_sale = sale_det

            # Build list
            items_rows = []
            for det in sale_det.get("detalles", []):
                items_rows.append(
                    ft.Row(
                        [
                            ft.Text(
                                f"{det.get('cantidad', 1)}x {det.get('producto')}",
                                size=12,
                                expand=True,
                            ),
                            ft.Text(
                                format_money(det.get('precio_unitario')),
                                size=12,
                                width=70,
                                text_align=ft.TextAlign.RIGHT,
                            ),
                            ft.Text(
                                format_money(det.get('subtotal')),
                                size=12,
                                width=70,
                                text_align=ft.TextAlign.RIGHT,
                            ),
                        ]
                    )
                )

            pay_rows = []
            for p in sale_det.get("metodos_pago", []):
                op_str = (
                    f" (Op: {p['numero_operacion']})"
                    if p.get("numero_operacion")
                    else ""
                )
                pay_rows.append(
                    ft.Row(
                        [
                            ft.Text(f"{p['tipo_pago']}{op_str}:", size=11),
                            ft.Text(format_money(p.get('monto')), size=11),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    )
                )

            doc = sale_det.get("documento") or {}
            num_doc = (
                f"{doc.get('numero_serie', '')}-{doc.get('numero_correlativo', '')}"
                if doc
                else "SIN COMPROBANTE"
            )

            # Void sale button only for admin, and only if sale status is PAGADO
            is_admin = (app_state.user_role or "").lower() == "admin"
            is_pagado = sale_det.get("estado") == "PAGADO"

            def make_void_handler(s_id):
                return lambda e: self._open_void_sale_modal(s_id)

            void_btn = ft.ElevatedButton(
                "Anular Venta",
                icon=ft.Icons.DELETE_FOREVER,
                style=ft.ButtonStyle(bgcolor=ERROR, color=ft.Colors.WHITE),
                visible=is_admin and is_pagado,
                on_click=make_void_handler(sale_id),
            )

            content = ft.Column(
                [
                    ft.Text(
                        f"Venta #{sale_det['id_venta']}",
                        size=14,
                        weight=ft.FontWeight.BOLD,
                    ),
                    ft.Text(
                        f"Comprobante: {doc.get('tipo_documento', 'BOLETA')} {num_doc}",
                        size=12,
                    ),
                    ft.Text(
                        f"Fecha: {sale_det.get('fecha_venta', '')[:19].replace('T', ' ')}",
                        size=11,
                    ),
                    ft.Text(f"Cajero: {sale_det.get('cajero', '')}", size=11),
                    ft.Text(f"Cliente: {sale_det.get('cliente', '')}", size=11),
                    ft.Text(
                        f"Estado de la Venta: {sale_det.get('estado', '')}",
                        color=SUCCESS if is_pagado else ERROR,
                        weight=ft.FontWeight.BOLD,
                        size=12,
                    ),
                    ft.Divider(height=10),
                    ft.Text(
                        "PRODUCTOS:",
                        size=12,
                        weight=ft.FontWeight.BOLD,
                        color=PRIMARY_DARK,
                    ),
                    ft.Column(items_rows, spacing=4),
                    ft.Divider(height=10),
                    ft.Row(
                        [
                            ft.Text("Subtotal:", size=11),
                            ft.Text(
                                format_money(sale_det.get('subtotal_productos')),
                                size=11,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Text("Descuento Canje:", size=11),
                            ft.Text(
                                format_money(safe_float(sale_det.get('subtotal_productos')) + safe_float(sale_det.get('total_igv')) - safe_float(sale_det.get('total'))),
                                size=11,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Text("IGV (18%):", size=11),
                            ft.Text(
                                format_money(sale_det.get('total_igv')), size=11
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Text("TOTAL:", size=13, weight=ft.FontWeight.BOLD),
                            ft.Text(
                                format_money(sale_det.get('total')),
                                size=13,
                                weight=ft.FontWeight.BOLD,
                                color=PRIMARY,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Divider(height=10),
                    ft.Text(
                        "MÉTODOS DE PAGO:",
                        size=11,
                        weight=ft.FontWeight.BOLD,
                        color=PRIMARY_DARK,
                    ),
                    ft.Column(pay_rows, spacing=2),
                    ft.Divider(height=10),
                    ft.Text(
                        f"Puntos Ganados: {sale_det.get('puntos_ganados', 0)} | Canjeados: {sale_det.get('puntos_utilizados', 0)}",
                        size=11,
                    ),
                ],
                spacing=8,
                width=360,
                height=450,
                scroll=ft.ScrollMode.AUTO,
            )

            self.detail_dlg = ft.AlertDialog(
                title=ft.Text("Detalle de Venta Completo"),
                content=content,
                actions=[
                    void_btn,
                    ft.TextButton(
                        "Cerrar", on_click=lambda e: self.page.close(self.detail_dlg)
                    ),
                ],
            )
            self.page.open(self.detail_dlg)

        except Exception as ex:
            self._show_toast(f"Error al cargar detalle de venta: {str(ex)}", ERROR)

    def _open_void_sale_modal(self, sale_id):
        self.void_justif = ft.TextField(
            label="Justificación de Anulación",
            hint_text="Escriba la razón de la anulación (obligatorio)...",
            multiline=True,
            min_lines=2,
            max_lines=4,
            border_color=PRIMARY,
        )
        self.void_error = ft.Text("", color=ERROR, size=13)
        self.void_confirm_btn = ft.ElevatedButton(
            "Confirmar Anulación",
            style=ft.ButtonStyle(bgcolor=ERROR, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._submit_void_sale, sale_id),
        )

        self.void_dlg = ft.AlertDialog(
            title=ft.Text("¿Anular Venta?"),
            content=ft.Column(
                [
                    ft.Text(
                        "Esta acción revertirá el stock de los productos, el kardex, los puntos y el saldo en caja. Es irreversible.",
                        color=TEXT_SECONDARY,
                    ),
                    self.void_justif,
                    self.void_error,
                ],
                spacing=10,
                width=400,
                height=180,
            ),
            actions=[
                ft.TextButton(
                    "Cancelar", on_click=lambda e: self.page.close(self.void_dlg)
                ),
                self.void_confirm_btn,
            ],
        )
        self.page.open(self.void_dlg)

    async def _submit_void_sale(self, sale_id):
        justif = (self.void_justif.value or "").strip()
        if not justif:
            self.void_error.value = "La justificación es obligatoria."
            self.page.update()
            return

        self.void_confirm_btn.disabled = True
        self.page.update()

        try:
            await api_client.put(
                f"/ventas/{sale_id}/anular", json={"justificacion": justif}
            )
            self.page.close(self.void_dlg)
            if hasattr(self, "detail_dlg"):
                self.page.close(self.detail_dlg)
            self._show_toast("Venta anulada correctamente.", SUCCESS)
            await self._load_sales()
        except APIError as ex:
            self.void_error.value = ex.message
            self.void_confirm_btn.disabled = False
            self.page.update()
        except Exception:
            self.void_error.value = "Error al conectar con la API"
            self.void_confirm_btn.disabled = False
            self.page.update()

    # --- TOAST/DIALOG HELPERS ---
    def _show_toast(self, text, color):
        from app.widgets.notify import notify_by_color
        notify_by_color(self.page, text, color)

    def _on_hist_date_from_change(self, e):
        if e.control.value:
            self.hist_date_from.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_hist_date_to_change(self, e):
        if e.control.value:
            self.hist_date_to.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()
