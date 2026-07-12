import logging
import httpx
import flet as ft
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
)
from app.views.usuarios import UsuariosView
from app.views.clientes import ClientesView
from app.views.categorias import CategoriasView
from app.views.productos import ProductosView
from app.views.inventario import InventarioView
from app.views.pos import POSView
from app.views.caja import CajaView
from app.views.puntos import PuntosView
from app.views.reportes import ReportesView
from app.views.logs import LogsView
from app.utils import format_money, safe_float



class DashboardView:
    def __init__(self, page: ft.Page, on_logout=None):
        self.page = page
        self.on_logout = on_logout
        self.current_section = "Dashboard"

    def build(self):
        # El área de contenido principal cambia según la pestaña seleccionada
        self.main_content = ft.Container(
            expand=True,
            padding=30,
            bgcolor=BACKGROUND,
            content=self._get_section_content(),
        )

        self.sidebar = self._build_sidebar()

        self.page.run_task(self._check_turno_actual)

        return ft.Row(
            [
                self.sidebar,
                ft.VerticalDivider(width=1, color=ft.Colors.GREY_200),
                self.main_content,
            ],
            expand=True,
            spacing=0,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )

    async def _check_turno_actual(self):
        from app.services.api_client import api_client
        try:
            res = await api_client.get("/caja/turno-actual")
            app_state.turno_abierto = True
            app_state.turno_id = res.get("id_turno")
        except Exception:
            app_state.turno_abierto = False
            app_state.turno_id = None

    def _build_sidebar(self):
        return ft.Container(
            width=240,
            bgcolor=PRIMARY_DARK,
            padding=ft.padding.only(top=10, left=10, right=10),
            content=self._build_sidebar_content(),
        )

    def _build_sidebar_content(self):
        role = (app_state.user_role or "cajero").lower()

        items_by_role = {
            "admin": [
                ("Dashboard", ft.Icons.DASHBOARD, "Dashboard"),
                ("POS", ft.Icons.POINT_OF_SALE, "POS"),
                ("Productos", ft.Icons.INVENTORY, "Productos"),
                ("Categorías", ft.Icons.CATEGORY, "Categorias"),
                ("Clientes", ft.Icons.PEOPLE, "Clientes"),
                ("Inventario", ft.Icons.WAREHOUSE, "Inventario"),
                ("Caja", ft.Icons.ACCOUNT_BALANCE_WALLET, "Caja"),
                ("Puntos", ft.Icons.CARD_GIFTCARD, "Puntos"),
                ("Reportes", ft.Icons.BAR_CHART, "Reportes"),
                ("Usuarios", ft.Icons.MANAGE_ACCOUNTS, "Usuarios"),
                ("Logs", ft.Icons.RECEIPT_LONG, "Logs"),
            ],
            "cajero": [
                ("Dashboard", ft.Icons.DASHBOARD, "Dashboard"),
                ("POS", ft.Icons.POINT_OF_SALE, "POS"),
                ("Clientes", ft.Icons.PEOPLE, "Clientes"),
                ("Caja", ft.Icons.ACCOUNT_BALANCE_WALLET, "Caja"),
            ],
            "almacen": [
                ("Dashboard", ft.Icons.DASHBOARD, "Dashboard"),
                ("Productos", ft.Icons.INVENTORY, "Productos"),
                ("Categorías", ft.Icons.CATEGORY, "Categorias"),
                ("Inventario", ft.Icons.WAREHOUSE, "Inventario"),
            ]
        }

        allowed_items = items_by_role.get(role, items_by_role["cajero"])

        nav_items = [
            self._build_nav_item(icon, label, section)
            for label, icon, section in allowed_items
        ]

        async def do_logout(e):
            if self.on_logout:
                self.on_logout()

        logout_btn = ft.Container(
            padding=ft.padding.symmetric(horizontal=20, vertical=12),
            border_radius=8,
            on_click=do_logout,
            on_hover=lambda e: setattr(
                e.control,
                "bgcolor",
                ft.Colors.RED_900 if e.data == "true" else "transparent",
            )
            or e.control.update(),
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.LOGOUT, color=ft.Colors.WHITE70, size=20),
                    ft.Text("Cerrar Sesión", color=ft.Colors.WHITE70, size=14),
                ],
                spacing=12,
            ),
        )

        return ft.Column(
            controls=[
                ft.Container(
                    padding=20,
                    content=ft.Column(
                        [
                            ft.Text(
                                "MitrufelyPOS",
                                size=20,
                                weight=ft.FontWeight.BOLD,
                                color=ft.Colors.WHITE,
                            ),
                            ft.Text(
                                f"{app_state.user_name}",
                                size=13,
                                color=ft.Colors.WHITE70,
                                weight=ft.FontWeight.W_600,
                            ),
                            ft.Text(
                                f"Rol: {app_state.user_role.upper()}",
                                size=11,
                                color=ft.Colors.WHITE54,
                            ),
                        ],
                        spacing=4,
                    ),
                ),
                ft.Divider(color=ft.Colors.WHITE24, height=1),
                ft.Container(height=10),
                ft.Column(controls=nav_items, spacing=4, expand=True),
                ft.Divider(color=ft.Colors.WHITE24, height=1),
                logout_btn,
                ft.Container(height=10),
            ],
            expand=True,
        )

    def _build_nav_item(self, icon, label, section_name):
        is_selected = self.current_section == section_name

        bgcolor = PRIMARY if is_selected else "transparent"
        icon_color = ft.Colors.WHITE if is_selected else ft.Colors.WHITE70
        text_color = ft.Colors.WHITE if is_selected else ft.Colors.WHITE70

        async def on_click(e):
            self.current_section = section_name
            self.main_content.content = self._get_section_content()
            self.sidebar.content = self._build_sidebar_content()
            self.page.update()

        def on_hover(e):
            if self.current_section != section_name:
                e.control.bgcolor = (
                    PRIMARY_DARK if e.data == "true" else "transparent"
                )
                e.control.update()

        return ft.Container(
            padding=ft.padding.symmetric(horizontal=20, vertical=12),
            bgcolor=bgcolor,
            border_radius=8,
            on_click=on_click,
            on_hover=on_hover,
            content=ft.Row(
                [
                    ft.Icon(icon, color=icon_color, size=20),
                    ft.Text(
                        label,
                        color=text_color,
                        size=14,
                        weight=ft.FontWeight.W_600
                        if is_selected
                        else ft.FontWeight.NORMAL,
                    ),
                ],
                spacing=12,
            ),
        )

    def _get_section_content(self):
        if self.current_section == "Dashboard":
            return self._build_dashboard_tab()
        elif self.current_section == "POS":
            return POSView(self.page).build()
        elif self.current_section == "Productos":
            return ProductosView(self.page).build()
        elif self.current_section == "Categorias":
            return CategoriasView(self.page).build()
        elif self.current_section == "Clientes":
            return ClientesView(self.page).build()
        elif self.current_section == "Inventario":
            return InventarioView(self.page).build()
        elif self.current_section == "Caja":
            return CajaView(self.page).build()
        elif self.current_section == "Puntos":
            return PuntosView(self.page).build()
        elif self.current_section == "Reportes":
            return ReportesView(self.page).build()
        elif self.current_section == "Usuarios":
            return UsuariosView(self.page).build()
        elif self.current_section == "Logs":
            return LogsView(self.page).build()
        else:
            return self._build_placeholder_tab(self.current_section)

    def _create_stat_card(self, title, value, subtext, icon, color, on_click=None):
        return ft.Container(
            bgcolor=ft.Colors.WHITE,
            padding=20,
            border_radius=12,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=10,
                color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
            ),
            col={"xs": 12, "sm": 6, "md": 3},
            on_click=on_click,
            on_hover=lambda e: setattr(e.control, "bgcolor", ft.Colors.GREY_50 if e.data == "true" else ft.Colors.WHITE) or e.control.update() if on_click else None,
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(
                                title,
                                size=14,
                                color=TEXT_SECONDARY,
                                weight=ft.FontWeight.W_500,
                            ),
                            ft.Text(
                                value,
                                size=24,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY,
                            ),
                            ft.Text(subtext, size=11, color=color),
                        ],
                        spacing=4,
                        expand=True,
                    ),
                    ft.Container(
                        padding=12,
                        bgcolor=ft.Colors.with_opacity(0.1, color),
                        border_radius=10,
                        content=ft.Icon(icon, color=color, size=28),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

    def _build_dashboard_tab(self):
        self.kpis_row = ft.ResponsiveRow(spacing=20, run_spacing=20)
        self.top_products_col = ft.Column(expand=True)
        self.hourly_chart_col = ft.Column(expand=True)
        self.alerts_col = ft.Column(expand=True)
        
        self.dashboard_content_area = ft.Column(
            [
                ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(
                                    "Resumen General",
                                    size=24,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXT_PRIMARY,
                                ),
                                ft.Text(
                                    "Bienvenido al panel de control de MitrufelyPOS",
                                    size=14,
                                    color=TEXT_SECONDARY,
                                ),
                            ],
                            spacing=4,
                        )
                    ]
                ),
                ft.Container(height=15),
                self.kpis_row,
                ft.Container(height=20),
                ft.ResponsiveRow(
                    [
                        ft.Container(
                            col={"xs": 12, "lg": 4},
                            bgcolor=ft.Colors.WHITE,
                            padding=20,
                            border_radius=12,
                            height=320,
                            shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
                            content=ft.Column(
                                [
                                    ft.Text("Top 5 Productos Vendidos Hoy", size=16, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                    ft.Container(height=10),
                                    self.top_products_col,
                                ]
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "lg": 4},
                            bgcolor=ft.Colors.WHITE,
                            padding=20,
                            border_radius=12,
                            height=320,
                            shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
                            content=ft.Column(
                                [
                                    ft.Text("Ventas por Hora (Hoy)", size=16, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                    ft.Container(height=10),
                                    self.hourly_chart_col,
                                ]
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "lg": 4},
                            bgcolor=ft.Colors.WHITE,
                            padding=20,
                            border_radius=12,
                            height=320,
                            shadow=ft.BoxShadow(spread_radius=1, blur_radius=10, color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
                            content=ft.Column(
                                [
                                    ft.Text("Alertas Críticas de Inventario", size=16, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                                    ft.Container(height=10),
                                    self.alerts_col,
                                ]
                            ),
                        ),
                    ],
                    spacing=20,
                    run_spacing=20,
                ),
            ],
            spacing=0,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )
        
        self.dashboard_container = ft.Container(
            content=ft.Container(
                content=ft.ProgressRing(color=PRIMARY),
                alignment=ft.alignment.center,
                expand=True,
            ),
            expand=True,
        )
        
        self.page.run_task(self._init_dashboard)
        
        return self.dashboard_container

    async def _init_dashboard(self):
        await self._refresh_dashboard_data()
        self.dashboard_container.content = self.dashboard_content_area
        self.page.update()
        self.page.run_task(self._dashboard_refresh_loop)

    async def _dashboard_refresh_loop(self):
        import asyncio
        while self.current_section == "Dashboard":
            await asyncio.sleep(60)
            if self.current_section != "Dashboard":
                break
            await self._refresh_dashboard_data()

    async def _refresh_dashboard_data(self):
        import datetime
        import asyncio
        from app.services.api_client import api_client
        
        hoy = datetime.date.today().isoformat()
        
        async def safe_get(url, params=None):
            try:
                return await api_client.get(url, params=params)
            except Exception as e:
                logging.info(f"Dashboard failed fetching {url}: {e}")
                return None

        # Fetch concurrently
        res_turno, res_rep_dia, res_rep_prod, res_stock_bajo, res_lotes, res_puntos, res_ventas = await asyncio.gather(
            safe_get("/caja/turno-actual"),
            safe_get("/reportes/ventas", {"agrupar_por": "dia", "fecha_desde": hoy, "fecha_hasta": hoy}),
            safe_get("/reportes/ventas", {"agrupar_por": "producto", "fecha_desde": hoy, "fecha_hasta": hoy}),
            safe_get("/reportes/stock-bajo"),
            safe_get("/lotes/proximos-vencer", {"dias": 7}),
            safe_get("/reportes/puntos", {"fecha_desde": hoy, "fecha_hasta": hoy}),
            safe_get("/ventas", {"fecha_desde": hoy, "fecha_hasta": hoy, "limite": 100})
        )
        
        # 1. Update KPIs
        sales_total = 0.0
        sales_count = 0
        if res_rep_dia and isinstance(res_rep_dia, list) and len(res_rep_dia) > 0:
            sales_total = float(res_rep_dia[0].get("total_ventas", 0.0))
            sales_count = int(res_rep_dia[0].get("ventas_count", 0))
        elif res_ventas and isinstance(res_ventas, dict):
            items = res_ventas.get("items", [])
            sales_total = sum(float(item.get("total", 0.0)) for item in items if item.get("estado") != "ANULADO")
            sales_count = sum(1 for item in items if item.get("estado") != "ANULADO")
            
        turno_abierto = False
        caja_name = "Sin Caja"
        saldo_caja = 0.0
        if res_turno and isinstance(res_turno, dict) and "id_turno" in res_turno:
            turno_abierto = True
            caja_name = res_turno.get("caja") or "General"
            saldo_caja = float(res_turno.get("saldo_esperado", 0.0))
            
        stock_bajo_count = 0
        if res_stock_bajo and isinstance(res_stock_bajo, list):
            stock_bajo_count = len(res_stock_bajo)
            
        puntos_total = 0
        if res_puntos and isinstance(res_puntos, dict):
            puntos_total = int(res_puntos.get("saldo_actual_total", 0))
            
        # Render KPI Cards
        self.kpis_row.controls = [
            self._create_stat_card(
                "Ventas del Día",
                format_money(sales_total),
                f"{sales_count} transacciones hoy",
                ft.Icons.ATTACH_MONEY,
                SUCCESS,
                on_click=lambda e: self._navigate_to("Reportes")
            ),
            self._create_stat_card(
                "Caja Actual",
                format_money(saldo_caja) if turno_abierto else "CERRADA",
                f"Caja: {caja_name}" if turno_abierto else "Turno no iniciado",
                ft.Icons.ACCOUNT_BALANCE_WALLET,
                SUCCESS if turno_abierto else ft.Colors.GREY_500,
                on_click=lambda e: self._navigate_to("Caja")
            ),
            self._create_stat_card(
                "Productos Stock Bajo",
                f"{stock_bajo_count} Prod.",
                "Requieren reabastecimiento" if stock_bajo_count > 0 else "Inventario óptimo",
                ft.Icons.WARNING_AMBER,
                ERROR if stock_bajo_count > 0 else SUCCESS,
                on_click=lambda e: self._navigate_to("Productos")
            ),
            self._create_stat_card(
                "Puntos Activos",
                f"{puntos_total} Pts",
                "Puntos en circulación",
                ft.Icons.CARD_GIFTCARD,
                PRIMARY,
                on_click=lambda e: self._navigate_to("Puntos")
            )
        ]
        
        # 2. Render Top Products Ranking
        top_rows = []
        if res_rep_prod and isinstance(res_rep_prod, list) and len(res_rep_prod) > 0:
            for i, r in enumerate(res_rep_prod[:5]):
                prod_name = r.get("producto") or "-"
                cant = r.get("cantidad_vendida", 0)
                tot = r.get("total_ventas")
                top_rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(ft.Text(f"{i+1}. {prod_name}", weight=ft.FontWeight.W_500)),
                            ft.DataCell(ft.Text(str(cant))),
                            ft.DataCell(ft.Text(format_money(tot), weight=ft.FontWeight.BOLD, color=PRIMARY)),
                        ]
                    )
                )
            self.top_products_col.controls = [
                ft.DataTable(
                    columns=[
                        ft.DataColumn(ft.Text("Producto")),
                        ft.DataColumn(ft.Text("Cant.")),
                        ft.DataColumn(ft.Text("Total")),
                    ],
                    rows=top_rows,
                )
            ]
        else:
            self.top_products_col.controls = [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Icon(ft.Icons.BAR_CHART_OUTLINED, color=ft.Colors.GREY_400, size=36),
                            ft.Text("Sin ventas de productos hoy", color=TEXT_SECONDARY, size=13),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=20,
                    alignment=ft.alignment.center,
                )
            ]
            
        # 3. Render Hourly Sales Chart
        hours_dict = {h: 0.0 for h in range(8, 22)} # hours 8 to 21
        sales_items = []
        if res_ventas and isinstance(res_ventas, dict):
            sales_items = res_ventas.get("items", [])
            
        for item in sales_items:
            if item.get("estado") == "ANULADO":
                continue
            fv = item.get("fecha_venta")
            if fv:
                try:
                    if "T" in fv:
                        time_part = fv.split("T")[1]
                    else:
                        time_part = fv.split(" ")[1]
                    hour = int(time_part.split(":")[0])
                    if hour in hours_dict:
                        hours_dict[hour] += float(item.get("total", 0.0))
                except Exception:
                    pass
                    
        max_hour_val = max(hours_dict.values()) if hours_dict else 0.0
        chart_items_list = []
        has_sales_today = any(v > 0 for v in hours_dict.values())
        
        if has_sales_today:
            for hr in sorted(hours_dict.keys()):
                val = hours_dict[hr]
                bar_width = (val / max_hour_val) * 120 if max_hour_val > 0 else 0
                hr_str = f"{hr:02d}:00"
                chart_items_list.append(
                    ft.Row(
                        [
                            ft.Text(hr_str, size=11, color=TEXT_SECONDARY, width=40),
                            ft.Container(
                                width=max(bar_width, 1) if val > 0 else 0,
                                height=10,
                                bgcolor=PRIMARY,
                                border_radius=5,
                            ),
                            ft.Text(format_money(val) if val > 0 else "-", size=11, color=TEXT_PRIMARY, weight=ft.FontWeight.W_500),
                        ],
                        spacing=8,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    )
                )
            self.hourly_chart_col.controls = [
                ft.Column(chart_items_list, spacing=6, scroll=ft.ScrollMode.AUTO)
            ]
        else:
            self.hourly_chart_col.controls = [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Icon(ft.Icons.SHOW_CHART, color=ft.Colors.GREY_400, size=36),
                            ft.Text("No hay transacciones hoy para graficar", color=TEXT_SECONDARY, size=13),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=20,
                    alignment=ft.alignment.center,
                )
            ]
            
        # 4. Render Unified Alerts
        alerts = []
        
        if res_lotes and isinstance(res_lotes, list):
            for lote in res_lotes:
                p_name = lote.get("producto") or "Producto"
                fv = lote.get("fecha_vencimiento") or ""
                stock_lote = lote.get("stock_actual", 0)
                if stock_lote > 0:
                    alerts.append({
                        "type": "lote",
                        "text": f"Lote de {p_name} vence el {fv[:10]} ({stock_lote} und.)",
                        "severity": "high",
                        "action": "Inventario"
                    })
                    
        if res_stock_bajo and isinstance(res_stock_bajo, list):
            for item in res_stock_bajo:
                p_name = item.get("nombre") or "Producto"
                stock_act = item.get("stock_actual", 0)
                stock_min = item.get("stock_minimo", 0)
                alerts.append({
                    "type": "stock",
                    "text": f"Producto {p_name} con stock bajo ({stock_act} / mín: {stock_min})",
                    "severity": "medium",
                    "action": "Productos"
                })
                
        alert_controls = []
        if len(alerts) > 0:
            alerts.sort(key=lambda x: 0 if x["severity"] == "high" else 1)
            for alert in alerts[:10]:
                color = ERROR if alert["severity"] == "high" else WARNING
                icon = ft.Icons.ERROR_OUTLINE if alert["severity"] == "high" else ft.Icons.WARNING_AMBER_OUTLINE
                
                # Make lambda capture scope explicitly
                def make_click(action_name):
                    return lambda e: self._navigate_to(action_name)
                    
                alert_controls.append(
                    ft.Container(
                        padding=10,
                        border_radius=8,
                        bgcolor=ft.Colors.with_opacity(0.05, color),
                        border=ft.border.all(1, ft.Colors.with_opacity(0.2, color)),
                        on_click=make_click(alert["action"]),
                        content=ft.Row(
                            [
                                ft.Icon(icon, color=color, size=18),
                                ft.Text(alert["text"], size=12, color=TEXT_PRIMARY, expand=True, max_lines=2),
                                ft.Icon(ft.Icons.ARROW_FORWARD_IOS, color=color, size=12),
                            ],
                            spacing=10,
                        )
                    )
                )
            self.alerts_col.controls = [
                ft.Column(alert_controls, spacing=8, scroll=ft.ScrollMode.AUTO)
            ]
        else:
            self.alerts_col.controls = [
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Icon(ft.Icons.CHECK_CIRCLE, color=SUCCESS, size=36),
                            ft.Text("¡Todo en orden! No hay alertas de inventario.", color=SUCCESS, weight=ft.FontWeight.W_600, size=13),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    ),
                    padding=20,
                    alignment=ft.alignment.center,
                )
            ]
            
        self.page.update()

    def _navigate_to(self, section_name):
        self.current_section = section_name
        self.main_content.content = self._get_section_content()
        self.sidebar.content = self._build_sidebar_content()
        self.page.update()

    def _build_placeholder_tab(self, name):
        return ft.Column(
            [
                ft.Text(
                    f"Módulo: {name}",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_PRIMARY,
                ),
                ft.Text(
                    "Este módulo se encuentra en desarrollo.",
                    size=14,
                    color=TEXT_SECONDARY,
                ),
                ft.Container(height=30),
                ft.Icon(ft.Icons.CONSTRUCTION, size=64, color=WARNING),
            ]
        )
