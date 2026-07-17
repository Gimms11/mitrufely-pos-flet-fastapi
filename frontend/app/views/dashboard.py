import datetime
import logging
import flet as ft
from app.stores.app_state import app_state
from app.design_system import (
    BURGUNDY, ORANGE, INK, INK_500, OUTLINE_VARIANT,
    SUCCESS, ERROR, WARNING, BONE, PRIMARY,
    TEXT_PRIMARY, TEXT_SECONDARY,
)
from app.ui import SurfaceCard
from app.components import StatCard
from app.utils import format_money, safe_float


class DashboardView:
    def __init__(self, page: ft.Page, on_logout=None, on_navigate=None):
        self.page = page
        self.on_logout = on_logout
        self.on_navigate = on_navigate
        self.current_section = "Dashboard"

    def build(self):
        return self._build_dashboard_tab()

    def _build_dashboard_tab(self):
        self.kpis_row = ft.ResponsiveRow(spacing=20, run_spacing=20)
        self.top_products_col = ft.Column(expand=True)
        self.hourly_chart_col = ft.Column(expand=True)
        self.alerts_col = ft.Column(expand=True)

        self.last_updated_text = ft.Text(
            f"Actualizado: {datetime.datetime.now().strftime('%H:%M:%S')}",
            size=11, color=INK_500,
        )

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
                            expand=True,
                        ),
                        self.last_updated_text,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.END,
                ),
                ft.Container(height=15),
                self.kpis_row,
                ft.Container(height=20),
                ft.ResponsiveRow(
                    [
                        ft.Container(
                            col={"xs": 12, "lg": 4},
                            height=320,
                            content=SurfaceCard(
                                title="Top 5 Productos Vendidos Hoy",
                                content=self.top_products_col,
                                expand=True,
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "lg": 4},
                            height=320,
                            content=SurfaceCard(
                                title="Ventas por Hora (Hoy)",
                                content=self.hourly_chart_col,
                                expand=True,
                            ),
                        ),
                        ft.Container(
                            col={"xs": 12, "lg": 4},
                            height=320,
                            content=SurfaceCard(
                                title="Alertas Críticas de Inventario",
                                content=self.alerts_col,
                                expand=True,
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
            StatCard(
                title="Ventas del Día",
                value=format_money(sales_total),
                subtext=f"{sales_count} transacciones hoy",
                icon=ft.Icons.ATTACH_MONEY,
                color=SUCCESS,
                on_click=lambda e: self.on_navigate("Reportes") if self.on_navigate else None,
            ),
            StatCard(
                title="Caja Actual",
                value=format_money(saldo_caja) if turno_abierto else "CERRADA",
                subtext=f"Caja: {caja_name}" if turno_abierto else "Turno no iniciado",
                icon=ft.Icons.ACCOUNT_BALANCE_WALLET,
                color=SUCCESS if turno_abierto else INK_500,
                on_click=lambda e: self.on_navigate("Caja") if self.on_navigate else None,
            ),
            StatCard(
                title="Productos Stock Bajo",
                value=f"{stock_bajo_count} Prod.",
                subtext="Requieren reabastecimiento" if stock_bajo_count > 0 else "Inventario óptimo",
                icon=ft.Icons.WARNING_AMBER,
                color=ERROR if stock_bajo_count > 0 else SUCCESS,
                on_click=lambda e: self.on_navigate("Productos") if self.on_navigate else None,
            ),
            StatCard(
                title="Puntos Activos",
                value=f"{puntos_total} Pts",
                subtext="Puntos en circulación",
                icon=ft.Icons.CARD_GIFTCARD,
                color=PRIMARY,
                on_click=lambda e: self.on_navigate("Puntos") if self.on_navigate else None,
            ),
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
                    expand=True,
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
        has_sales_today = any(v > 0 for v in hours_dict.values())

        if has_sales_today:
            max_val = max_hour_val if max_hour_val > 0 else 1.0
            groups = []
            for hr in sorted(hours_dict.keys()):
                val = hours_dict[hr]
                is_peak = (val == max_hour_val and val > 0)
                groups.append(ft.BarChartGroup(
                    x=hr - 8,  # 0-indexed x position (8:00 -> 0)
                    bar_rods=[ft.BarChartRod(
                        from_y=0, to_y=val, width=22,
                        color=ORANGE if is_peak else BURGUNDY,
                        bg_color=OUTLINE_VARIANT,
                        border_radius=ft.border_radius.all(4),
                        tooltip=f"{hr:02d}:00 — {format_money(val)}",
                    )],
                ))
            chart = ft.BarChart(
                bar_groups=groups,
                animate=ft.Animation(400, ft.AnimationCurve.EASE_OUT),
                left_axis=ft.ChartAxis(
                    labels=[ft.ChartAxisLabel(value=v, label=ft.Text(format_money(v), size=10, color=INK_500))
                            for v in [0, max_val / 2, max_val]],
                ),
                bottom_axis=ft.ChartAxis(
                    labels=[ft.ChartAxisLabel(value=hr - 8, label=ft.Text(f"{hr:02d}", size=10, color=INK_500))
                            for hr in sorted(hours_dict.keys())],
                ),
                interactive=True,
                expand=True,
            )
            self.hourly_chart_col.controls = [chart]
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
                    return lambda e: self.on_navigate(action_name) if self.on_navigate else None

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

        # Refresh the "last updated" chip
        self.last_updated_text.value = f"Actualizado: {datetime.datetime.now().strftime('%H:%M:%S')}"

        self.page.update()
