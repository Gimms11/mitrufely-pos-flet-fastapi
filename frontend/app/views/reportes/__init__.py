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


class ReportesView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.categories = []
        self.users = []
        self.user_names_map = {}

    def build(self):
        role = (app_state.user_role or "").lower()
        tabs_list = []

        if role == "admin":
            tabs_list.append(ft.Tab(text="Reporte de Ventas", icon=ft.Icons.BAR_CHART, content=self._build_ventas_tab()))
            tabs_list.append(ft.Tab(text="Stock Bajo", icon=ft.Icons.WARNING, content=self._build_stock_tab()))
            tabs_list.append(ft.Tab(text="Cuadre de Caja", icon=ft.Icons.ACCOUNT_BALANCE_WALLET, content=self._build_cuadre_tab()))
            tabs_list.append(ft.Tab(text="Reporte Puntos", icon=ft.Icons.CARD_GIFTCARD, content=self._build_puntos_tab()))
        elif role == "almacen":
            tabs_list.append(ft.Tab(text="Stock Bajo", icon=ft.Icons.WARNING, content=self._build_stock_tab()))
        else:
            # Standard cajero has no reports
            return ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.LOCK, color=ERROR, size=48),
                        ft.Text("Acceso Denegado: Su rol no tiene acceso a reportes.", size=16, color=ERROR, weight=ft.FontWeight.BOLD),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                alignment=ft.alignment.center,
                expand=True,
            )

        self.tabs = ft.Tabs(
            selected_index=0,
            animation_duration=300,
            tabs=tabs_list,
            expand=True,
            on_change=self._on_tab_change,
        )

        self.page.run_task(self._initial_load)
        return self.tabs

    async def _initial_load(self):
        role = (app_state.user_role or "").lower()
        if role == "admin":
            await self._load_categories()
            await self._load_users()
            await self._load_ventas_report()
        elif role == "almacen":
            await self._load_stock_report()

    async def _on_tab_change(self, e):
        role = (app_state.user_role or "").lower()
        if role == "admin":
            idx = self.tabs.selected_index
            if idx == 0:
                await self._load_ventas_report()
            elif idx == 1:
                await self._load_stock_report()
            elif idx == 2:
                await self._load_cuadre_report()
            elif idx == 3:
                await self._load_puntos_report()
        elif role == "almacen":
            await self._load_stock_report()

    async def _load_categories(self):
        try:
            self.categories = await api_client.get("/categorias/")
        except Exception:
            self.categories = []

    async def _load_users(self):
        try:
            # Fetch users to populate filtering lists
            res = await api_client.get("/usuarios/", params={"limite": 50})
            self.users = res.get("items", [])
            self.user_names_map = {
                str(u["id_usuario"]): f"{u['nombres']} {u.get('apellidos') or ''}".strip()
                for u in self.users
            }
        except Exception:
            self.users = []
            self.user_names_map = {}

    # --- VENTAS REPORT TAB ---
    def _build_ventas_tab(self):
        self.v_picker_from = ft.DatePicker(
            on_change=self._on_v_date_from_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        )
        self.v_picker_to = ft.DatePicker(
            on_change=self._on_v_date_to_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now(),
        )
        self.page.overlay.append(self.v_picker_from)
        self.page.overlay.append(self.v_picker_to)

        self.v_date_from = ft.TextField(
            label="Desde",
            value=datetime.date.today().replace(day=1).isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.v_picker_from),
            col={"xs": 6, "sm": 3, "md": 2},
        )
        self.v_date_to = ft.TextField(
            label="Hasta",
            value=datetime.date.today().isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.v_picker_to),
            col={"xs": 6, "sm": 3, "md": 2},
        )
        self.v_cat = ft.Dropdown(
            label="Categoría",
            border_color=PRIMARY,
            col={"xs": 12, "sm": 6, "md": 3},
        )
        self.v_group = ft.Dropdown(
            label="Agrupar por",
            value="producto",
            options=[
                ft.dropdown.Option("producto", "Producto"),
                ft.dropdown.Option("categoria", "Categoría"),
                ft.dropdown.Option("dia", "Día"),
                ft.dropdown.Option("cajero", "Cajero"),
            ],
            border_color=PRIMARY,
            col={"xs": 12, "sm": 6, "md": 3},
        )
        self.v_filter_btn = ft.ElevatedButton(
            "Consultar",
            icon=ft.Icons.SEARCH,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._load_ventas_report),
            height=48,
            col={"xs": 12, "sm": 6, "md": 2},
        )

        self.v_table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=30,
            expand=True,
        )

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Container(
                    content=ft.ResponsiveRow(
                        [self.v_date_from, self.v_date_to, self.v_cat, self.v_group, self.v_filter_btn],
                        spacing=10, run_spacing=10,
                    ),
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=15,
                    shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.02, ft.Colors.BLACK)),
                ),
                ft.Container(height=10),
                ft.Container(
                    content=self.v_table_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=10,
                    shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
                )
            ],
            expand=True,
        )

    async def _load_ventas_report(self):
        self.v_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        # Update categories options dynamically
        cat_opts = [ft.dropdown.Option("ALL", "Todas")]
        for c in self.categories:
            cat_opts.append(ft.dropdown.Option(str(c["id_categoria"]), c["nombre"]))
        self.v_cat.options = cat_opts
        if not self.v_cat.value:
            self.v_cat.value = "ALL"

        params = {
            "fecha_desde": (self.v_date_from.value or "").strip(),
            "fecha_hasta": (self.v_date_to.value or "").strip(),
            "agrupar_por": self.v_group.value,
        }
        
        cval = self.v_cat.value
        if cval and cval != "ALL":
            params["id_categoria"] = int(cval)

        try:
            res = await api_client.get("/reportes/ventas", params=params)
            
            if not res:
                self.v_table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.BAR_CHART_OUTLINED, size=48, color=TEXT_SECONDARY),
                        ft.Text("No hay registros de ventas para los filtros aplicados.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                group_col = self.v_group.value.capitalize()
                is_product_group = (self.v_group.value == "producto")
                
                for r in res:
                    # fields can depend on grouping
                    if self.v_group.value == "cajero":
                        item_id_str = str(r.get("producto"))
                        item_name = self.user_names_map.get(item_id_str, f"Cajero #{item_id_str}")
                    else:
                        item_name = r.get("producto") or r.get("categoria") or r.get("cajero") or "-"
                    
                    cells = [
                        ft.DataCell(ft.Text(str(item_name))),
                    ]
                    if is_product_group:
                        cells.append(ft.DataCell(ft.Text(r.get("categoria") or "-")))
                    
                    cells.extend([
                        ft.DataCell(ft.Text(str(r.get("cantidad_vendida", 0)))),
                        ft.DataCell(ft.Text(format_money(r.get('total_ventas')), weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(str(r.get("ventas_count", 0)))),
                    ])
                    
                    rows.append(ft.DataRow(cells=cells))

                columns = [
                    ft.DataColumn(ft.Text(group_col)),
                ]
                if is_product_group:
                    columns.append(ft.DataColumn(ft.Text("Categoría")))
                columns.extend([
                    ft.DataColumn(ft.Text("Cantidad Vendida")),
                    ft.DataColumn(ft.Text("Total Recaudado")),
                    ft.DataColumn(ft.Text("Transacciones")),
                ])

                self.v_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=columns,
                                    rows=rows,
                                )
                            ],
                            scroll=ft.ScrollMode.AUTO,
                        )
                    ],
                    expand=True,
                )
                self.v_table_container.alignment = ft.alignment.top_left
        except Exception as ex:
            self.v_table_container.content = ft.Text(f"Error al cargar reporte de ventas: {str(ex)}", color=ERROR)
        self.page.update()

    # --- STOCK REPORT TAB ---
    def _build_stock_tab(self):
        self.s_table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=30,
            expand=True,
        )

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Text("Alertas de Stock Crítico", size=18, weight=ft.FontWeight.BOLD),
                ft.Text("Listado de productos con stock actual menor al límite mínimo configurado.", size=13, color=TEXT_SECONDARY),
                ft.Container(height=10),
                ft.Container(
                    content=self.s_table_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=10,
                    shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
                )
            ],
            expand=True,
        )

    async def _load_stock_report(self):
        self.s_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        try:
            res = await api_client.get("/reportes/stock-bajo")
            
            if not res:
                self.s_table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=48, color=SUCCESS),
                        ft.Text("¡Excelente! Todos los productos están con stock óptimo.", color=SUCCESS, weight=ft.FontWeight.W_600),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for p in res:
                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(p.get("nombre") or "-")),
                                ft.DataCell(ft.Text(p.get("categoria") or "-")),
                                ft.DataCell(ft.Text(str(p.get("stock_actual", 0)), color=ERROR, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(ft.Text(str(p.get("stock_minimo", 0)))),
                                ft.DataCell(ft.Text(str(p.get("deficit", 0)), color=ERROR, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(ft.Text(format_money(p.get('precio')))),
                            ]
                        )
                    )

                self.s_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=[
                                        ft.DataColumn(ft.Text("Producto")),
                                        ft.DataColumn(ft.Text("Categoría")),
                                        ft.DataColumn(ft.Text("Stock Actual")),
                                        ft.DataColumn(ft.Text("Stock Mínimo")),
                                        ft.DataColumn(ft.Text("Déficit")),
                                        ft.DataColumn(ft.Text("Precio")),
                                    ],
                                    rows=rows,
                                )
                            ],
                            scroll=ft.ScrollMode.AUTO,
                        )
                    ],
                    expand=True,
                )
                self.s_table_container.alignment = ft.alignment.top_left
        except Exception as ex:
            self.s_table_container.content = ft.Text(f"Error al cargar alerta de stocks: {str(ex)}", color=ERROR)
        self.page.update()

    # --- CUADRE REPORT TAB ---
    def _build_cuadre_tab(self):
        self.c_picker_from = ft.DatePicker(
            on_change=self._on_c_date_from_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        )
        self.c_picker_to = ft.DatePicker(
            on_change=self._on_c_date_to_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now(),
        )
        self.page.overlay.append(self.c_picker_from)
        self.page.overlay.append(self.c_picker_to)

        self.c_date_from = ft.TextField(
            label="Desde",
            value=datetime.date.today().replace(day=1).isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.c_picker_from),
            col={"xs": 6, "sm": 3, "md": 2},
        )
        self.c_date_to = ft.TextField(
            label="Hasta",
            value=datetime.date.today().isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.c_picker_to),
            col={"xs": 6, "sm": 3, "md": 2},
        )
        self.c_user = ft.Dropdown(
            label="Cajero",
            border_color=PRIMARY,
            col={"xs": 12, "sm": 6, "md": 6},
        )
        self.c_filter_btn = ft.ElevatedButton(
            "Consultar",
            icon=ft.Icons.SEARCH,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._load_cuadre_report),
            height=48,
            col={"xs": 12, "sm": 6, "md": 2},
        )

        self.c_table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=30,
            expand=True,
        )

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Container(
                    content=ft.ResponsiveRow(
                        [self.c_date_from, self.c_date_to, self.c_user, self.c_filter_btn],
                        spacing=10, run_spacing=10,
                    ),
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=15,
                    shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.02, ft.Colors.BLACK)),
                ),
                ft.Container(height=10),
                ft.Container(
                    content=self.c_table_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=10,
                    shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
                )
            ],
            expand=True,
        )

    async def _load_cuadre_report(self):
        self.c_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        # Update users options dynamically
        user_opts = [ft.dropdown.Option("ALL", "Todos los cajeros")]
        for u in self.users:
            fullname = f"{u['nombres']} {u.get('apellidos') or ''}".strip()
            user_opts.append(ft.dropdown.Option(str(u["id_usuario"]), fullname))
        self.c_user.options = user_opts
        if not self.c_user.value:
            self.c_user.value = "ALL"

        params = {
            "fecha_desde": (self.c_date_from.value or "").strip(),
            "fecha_hasta": (self.c_date_to.value or "").strip(),
        }
        
        uval = self.c_user.value
        if uval and uval != "ALL":
            params["id_usuario"] = int(uval)

        try:
            res = await api_client.get("/reportes/cuadre-caja", params=params)
            
            if not res:
                self.c_table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED, size=48, color=TEXT_SECONDARY),
                        ft.Text("No hay cuadres registrados para los filtros aplicados.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for cuadre in res:
                    diff = safe_float(cuadre.get("diferencia", 0.0))
                    diff_color = SUCCESS if diff == 0.0 else (WARNING if diff > 0.0 else ERROR)
                    
                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"#{cuadre['id_turno']}")),
                                ft.DataCell(ft.Text(cuadre.get("caja") or "-")),
                                ft.DataCell(ft.Text(cuadre.get("usuario") or "-")),
                                ft.DataCell(ft.Text(cuadre.get("fecha_apertura", "")[:16].replace("T", " "))),
                                ft.DataCell(ft.Text(cuadre.get("fecha_cierre", "")[:16].replace("T", " ") if cuadre.get("fecha_cierre") else "-")),
                                ft.DataCell(ft.Text(format_money(cuadre.get('saldo_inicial')))),
                                ft.DataCell(ft.Text(format_money(cuadre.get('saldo_esperado')))),
                                ft.DataCell(ft.Text(format_money(cuadre.get('saldo_final_real')) if cuadre.get("saldo_final_real") is not None else "-")),
                                ft.DataCell(ft.Text(format_money(diff), color=diff_color, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(ft.Text(str(cuadre.get("cantidad_ventas", 0)))),
                            ]
                        )
                    )

                self.c_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=[
                                        ft.DataColumn(ft.Text("Turno")),
                                        ft.DataColumn(ft.Text("Caja")),
                                        ft.DataColumn(ft.Text("Cajero")),
                                        ft.DataColumn(ft.Text("Apertura")),
                                        ft.DataColumn(ft.Text("Cierre")),
                                        ft.DataColumn(ft.Text("S. Inicial")),
                                        ft.DataColumn(ft.Text("S. Esperado")),
                                        ft.DataColumn(ft.Text("S. Contado")),
                                        ft.DataColumn(ft.Text("Diferencia")),
                                        ft.DataColumn(ft.Text("Ventas")),
                                    ],
                                    rows=rows,
                                )
                            ],
                            scroll=ft.ScrollMode.AUTO,
                        )
                    ],
                    expand=True,
                )
                self.c_table_container.alignment = ft.alignment.top_left
        except Exception as ex:
            self.c_table_container.content = ft.Text(f"Error al cargar reporte de cuadres: {str(ex)}", color=ERROR)
        self.page.update()

    # --- PUNTOS REPORT TAB ---
    def _build_puntos_tab(self):
        self.pt_picker_from = ft.DatePicker(
            on_change=self._on_pt_date_from_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        )
        self.pt_picker_to = ft.DatePicker(
            on_change=self._on_pt_date_to_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now(),
        )
        self.page.overlay.append(self.pt_picker_from)
        self.page.overlay.append(self.pt_picker_to)

        self.pt_date_from = ft.TextField(
            label="Desde",
            value=datetime.date.today().replace(day=1).isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.pt_picker_from),
            col={"xs": 6, "sm": 3, "md": 4},
        )
        self.pt_date_to = ft.TextField(
            label="Hasta",
            value=datetime.date.today().isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.pt_picker_to),
            col={"xs": 6, "sm": 3, "md": 4},
        )
        self.pt_filter_btn = ft.ElevatedButton(
            "Consultar",
            icon=ft.Icons.SEARCH,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._load_puntos_report),
            height=48,
            col={"xs": 12, "sm": 6, "md": 4},
        )

        # Summary numbers
        self.pt_acumulado = ft.Text("0", size=20, weight=ft.FontWeight.BOLD, color=SUCCESS)
        self.pt_canjeado = ft.Text("0", size=20, weight=ft.FontWeight.BOLD, color=ERROR)
        self.pt_expirado = ft.Text("0", size=20, weight=ft.FontWeight.BOLD, color=TEXT_SECONDARY)
        self.pt_clientes = ft.Text("0", size=20, weight=ft.FontWeight.BOLD, color=PRIMARY)

        summary_row = ft.Row(
            [
                self._create_summary_card("Acumulados", self.pt_acumulado, ft.Icons.ADD_CIRCLE, SUCCESS),
                self._create_summary_card("Canjeados", self.pt_canjeado, ft.Icons.REMOVE_CIRCLE, ERROR),
                self._create_summary_card("Expirados", self.pt_expirado, ft.Icons.TIMER_OFF, TEXT_SECONDARY),
                self._create_summary_card("Clientes con Puntos", self.pt_clientes, ft.Icons.PEOPLE, PRIMARY),
            ],
            spacing=15,
        )

        self.pt_table_container = ft.Container(
            content=ft.Text("Presione Consultar.", color=TEXT_SECONDARY),
            alignment=ft.alignment.center,
            padding=15,
            expand=True,
        )

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Container(
                    content=ft.ResponsiveRow(
                        [self.pt_date_from, self.pt_date_to, self.pt_filter_btn],
                        spacing=10, run_spacing=10,
                    ),
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=15,
                    shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.02, ft.Colors.BLACK)),
                ),
                ft.Container(height=10),
                summary_row,
                ft.Divider(height=20),
                ft.Text("Ranking de Clientes Destacados", size=15, weight=ft.FontWeight.BOLD, color=PRIMARY_DARK),
                ft.Container(
                    content=self.pt_table_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=10,
                    shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
                )
            ],
            expand=True,
            scroll=ft.ScrollMode.AUTO,
        )

    def _create_summary_card(self, label, value_ctrl, icon, color):
        return ft.Container(
            expand=True,
            bgcolor=ft.Colors.WHITE,
            padding=15,
            border_radius=10,
            shadow=ft.BoxShadow(spread_radius=1, blur_radius=5, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
            content=ft.Row(
                [
                    ft.Column([ft.Text(label, size=11, color=TEXT_SECONDARY), value_ctrl], spacing=2, expand=True),
                    ft.Icon(icon, color=color, size=24),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            )
        )

    async def _load_puntos_report(self):
        self.pt_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        params = {
            "fecha_desde": (self.pt_date_from.value or "").strip(),
            "fecha_hasta": (self.pt_date_to.value or "").strip(),
        }

        try:
            res = await api_client.get("/reportes/puntos", params=params)
            
            # Populate KPI metrics
            self.pt_acumulado.value = str(res.get("puntos_acumulados", 0))
            self.pt_canjeado.value = str(res.get("puntos_canjeados", 0))
            self.pt_expirado.value = str(res.get("puntos_expirados", 0))
            self.pt_clientes.value = str(res.get("clientes_con_puntos", 0))
            
            top_clients = res.get("top_clientes", [])
            
            if not top_clients:
                self.pt_table_container.content = ft.Text("No hay clientes destacados en este período.", color=TEXT_SECONDARY)
            else:
                rows = []
                for c in top_clients:
                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"#{c.get('id_cliente')}")),
                                ft.DataCell(ft.Text(c.get("cliente") or "-")),
                                ft.DataCell(ft.Text(str(c.get("puntos_actuales", 0)), weight=ft.FontWeight.BOLD, color=PRIMARY)),
                                ft.DataCell(ft.Text(str(c.get("total_acumulado_historico", 0)))),
                            ]
                        )
                    )

                self.pt_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=[
                                        ft.DataColumn(ft.Text("ID Cliente")),
                                        ft.DataColumn(ft.Text("Nombre Cliente")),
                                        ft.DataColumn(ft.Text("Puntos Actuales")),
                                        ft.DataColumn(ft.Text("Total Histórico Acumulado")),
                                    ],
                                    rows=rows,
                                )
                            ],
                            scroll=ft.ScrollMode.AUTO,
                        )
                    ],
                    expand=True,
                )
                self.pt_table_container.alignment = ft.alignment.top_left
        except Exception as ex:
            self.pt_table_container.content = ft.Text(f"Error al cargar reporte de puntos: {str(ex)}", color=ERROR)
        self.page.update()

    # --- DATE PICKER HANDLERS ---
    def _on_v_date_from_change(self, e):
        if e.control.value:
            self.v_date_from.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_v_date_to_change(self, e):
        if e.control.value:
            self.v_date_to.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_c_date_from_change(self, e):
        if e.control.value:
            self.c_date_from.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_c_date_to_change(self, e):
        if e.control.value:
            self.c_date_to.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_pt_date_from_change(self, e):
        if e.control.value:
            self.pt_date_from.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_pt_date_to_change(self, e):
        if e.control.value:
            self.pt_date_to.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()
