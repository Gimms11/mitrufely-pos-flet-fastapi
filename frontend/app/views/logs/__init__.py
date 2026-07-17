import flet as ft
from app.services.api_client import api_client, APIError
from app.stores.app_state import app_state
from app.design_system import (
    BURGUNDY as PRIMARY,
    BURGUNDY_DARK as PRIMARY_DARK,
    BONE as SURFACE,
    INK as TEXT_PRIMARY,
    INK_500 as TEXT_SECONDARY,
    SUCCESS,
    ERROR,
    WARNING,
    MONO,
    ELEVATION_1,
)
import datetime

class LogsView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.logs = []
        self.total_logs = 0
        self.logs_page = 1
        self.logs_limit = 20

    def build(self):
        # Role validation
        role = (app_state.user_role or "").lower()
        if role != "admin":
            return ft.Container(
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.LOCK, color=ERROR, size=48),
                        ft.Text("Acceso Denegado: Sólo administradores pueden ver los logs.", size=16, color=ERROR, weight=ft.FontWeight.BOLD),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                alignment=ft.alignment.center,
                expand=True,
            )

        # Date Pickers
        self.picker_from = ft.DatePicker(
            on_change=self._on_date_from_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        )
        self.picker_to = ft.DatePicker(
            on_change=self._on_date_to_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now(),
        )
        self.page.overlay.append(self.picker_from)
        self.page.overlay.append(self.picker_to)

        # Filters
        self.f_user_id = ft.TextField(
            label="ID Usuario",
            border_color=PRIMARY,
            col={"xs": 12, "sm": 6, "md": 1.5},
        )
        
        self.f_modulo = ft.Dropdown(
            label="Módulo",
            value="ALL",
            options=[
                ft.dropdown.Option("ALL", "Todos"),
                ft.dropdown.Option("auth", "Auth"),
                ft.dropdown.Option("usuarios", "Usuarios"),
                ft.dropdown.Option("clientes", "Clientes"),
                ft.dropdown.Option("categorias", "Categorías"),
                ft.dropdown.Option("productos", "Productos"),
                ft.dropdown.Option("lotes", "Lotes"),
                ft.dropdown.Option("ventas", "Ventas"),
                ft.dropdown.Option("caja", "Caja/Turnos"),
                ft.dropdown.Option("puntos", "Puntos/Promo"),
                ft.dropdown.Option("config", "Configuración"),
            ],
            border_color=PRIMARY,
            col={"xs": 12, "sm": 6, "md": 2.5},
        )

        self.f_accion = ft.Dropdown(
            label="Acción",
            value="ALL",
            options=[
                ft.dropdown.Option("ALL", "Todos"),
                ft.dropdown.Option("LOGIN", "LOGIN"),
                ft.dropdown.Option("LOGOUT", "LOGOUT"),
                ft.dropdown.Option("CREAR_VENTA", "CREAR_VENTA"),
                ft.dropdown.Option("ANULAR_VENTA", "ANULAR_VENTA"),
                ft.dropdown.Option("ABRIR_TURNO", "ABRIR_TURNO"),
                ft.dropdown.Option("CERRAR_TURNO", "CERRAR_TURNO"),
                ft.dropdown.Option("CREAR_USUARIO", "CREAR_USUARIO"),
                ft.dropdown.Option("EDITAR_USUARIO", "EDITAR_USUARIO"),
                ft.dropdown.Option("DESACTIVAR_USUARIO", "DESACTIVAR_USUARIO"),
                ft.dropdown.Option("INGRESO_LOTE", "INGRESO_LOTE"),
                ft.dropdown.Option("REGISTRAR_MERMA", "REGISTRAR_MERMA"),
                ft.dropdown.Option("CANJEAR_PUNTOS", "CANJEAR_PUNTOS"),
                ft.dropdown.Option("CAMBIAR_CONFIGURACION", "CAMBIAR_CONFIGURACION"),
            ],
            border_color=PRIMARY,
            col={"xs": 12, "sm": 6, "md": 2.5},
        )

        self.f_date_from = ft.TextField(
            label="Desde",
            value=datetime.date.today().replace(day=1).isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.picker_from),
            col={"xs": 6, "sm": 3, "md": 2},
        )

        self.f_date_to = ft.TextField(
            label="Hasta",
            value=datetime.date.today().isoformat(),
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.picker_to),
            col={"xs": 6, "sm": 3, "md": 2},
        )

        self.filter_btn = ft.ElevatedButton(
            "Filtrar",
            icon=ft.Icons.FILTER_ALT,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=SURFACE),
            on_click=self._on_filter_click,
            col={"xs": 12, "sm": 6, "md": 1.5},
            height=48,
        )

        self.filters_container = ft.Container(
            content=ft.ResponsiveRow(
                [
                    self.f_user_id,
                    self.f_modulo,
                    self.f_accion,
                    self.f_date_from,
                    self.f_date_to,
                    self.filter_btn,
                ],
                spacing=10,
                run_spacing=10,
            ),
            bgcolor=SURFACE,
            border_radius=12,
            padding=15,
            shadow=ELEVATION_1,
        )

        # Table container
        self.table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=50,
            expand=True,
        )

        # Pagination
        self.prev_btn = ft.IconButton(ft.Icons.ARROW_BACK, on_click=self._prev_page, disabled=True)
        self.next_btn = ft.IconButton(ft.Icons.ARROW_FORWARD, on_click=self._next_page, disabled=True)
        self.page_indicator = ft.Text("Página 1", size=13, color=TEXT_SECONDARY)

        self.view_column = ft.Column(
            [
                ft.Container(height=10),
                ft.Text("Logs de Auditoría del Sistema", size=24, weight=ft.FontWeight.BOLD, color=TEXT_PRIMARY),
                ft.Text("Registro de actividades y traza de auditoría de seguridad.", size=14, color=TEXT_SECONDARY),
                self.filters_container,
                ft.Container(height=10),
                ft.Container(
                    content=self.table_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=10,
                    shadow=ELEVATION_1,
                ),
                ft.Row(
                    [
                        self.prev_btn,
                        self.page_indicator,
                        self.next_btn,
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=10,
                )
            ],
            expand=True,
            spacing=0,
        )

        self.page.run_task(self._load_logs)
        return self.view_column

    async def _load_logs(self):
        self.table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        params = {
            "pagina": self.logs_page,
            "limite": self.logs_limit,
        }

        uid = (self.f_user_id.value or "").strip()
        mod = self.f_modulo.value
        acc = self.f_accion.value
        f_from = (self.f_date_from.value or "").strip()
        f_to = (self.f_date_to.value or "").strip()

        if uid:
            try:
                params["id_usuario"] = int(uid)
            except ValueError:
                pass
        if mod and mod != "ALL":
            params["modulo"] = mod
        if acc and acc != "ALL":
            params["accion"] = acc
        if f_from:
            params["fecha_desde"] = f_from
        if f_to:
            params["fecha_hasta"] = f_to

        try:
            res = await api_client.get("/logs", params=params)
            self.logs = res.get("items", [])
            self.total_logs = res.get("total", 0)

            if not self.logs:
                self.table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.RECEIPT_LONG_OUTLINED, size=48, color=TEXT_SECONDARY),
                        ft.Text("No se encontraron registros de auditoría.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for log in self.logs:
                    fecha_str = log.get("fecha", "")
                    try:
                        # Format ISO to local readable datetime (e.g. YYYY-MM-DD HH:MM:SS)
                        dt = datetime.datetime.fromisoformat(fecha_str.replace("Z", "+00:00"))
                        fecha_formatted = dt.strftime("%Y-%m-%d %I:%M:%S %p")
                    except Exception:
                        fecha_formatted = fecha_str[:19].replace("T", " ")

                    # style some actions
                    action = log.get("accion", "")
                    action_color = TEXT_PRIMARY
                    if action in ["LOGIN", "ABRIR_TURNO", "CREAR_VENTA"]:
                        action_color = SUCCESS
                    elif action in ["LOGOUT", "ANULAR_VENTA", "CERRAR_TURNO", "DESACTIVAR_USUARIO", "REGISTRAR_MERMA"]:
                        action_color = ERROR
                    elif action in ["EDITAR_USUARIO", "CAMBIAR_CONFIGURACION"]:
                        action_color = WARNING

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"#{log.get('id_log', '')}")),
                                ft.DataCell(ft.Text(log.get("usuario") or f"ID: {log.get('id_usuario', '')}")),
                                ft.DataCell(ft.Text((log.get("modulo") or "").upper())),
                                ft.DataCell(ft.Text(action, color=action_color, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(ft.Text(log.get("detalle") or "-", font_family=MONO, size=12)),
                                ft.DataCell(ft.Text(log.get("ip_origen") or "-")),
                                ft.DataCell(ft.Text(fecha_formatted)),
                            ]
                        )
                    )

                self.table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    expand=True,
                                    columns=[
                                        ft.DataColumn(ft.Text("ID")),
                                        ft.DataColumn(ft.Text("Usuario")),
                                        ft.DataColumn(ft.Text("Módulo")),
                                        ft.DataColumn(ft.Text("Acción")),
                                        ft.DataColumn(ft.Text("Detalle")),
                                        ft.DataColumn(ft.Text("IP Origen")),
                                        ft.DataColumn(ft.Text("Fecha/Hora")),
                                    ],
                                    rows=rows,
                                )
                            ],
                            scroll=ft.ScrollMode.AUTO,
                            expand=True,
                            alignment=ft.MainAxisAlignment.CENTER,
                        )
                    ],
                    expand=True,
                )
                self.table_container.alignment = ft.alignment.top_center

            # update pagination
            total_pages = max(1, (self.total_logs + self.logs_limit - 1) // self.logs_limit)
            self.page_indicator.value = f"Página {self.logs_page} de {total_pages} (Total: {self.total_logs})"
            self.prev_btn.disabled = self.logs_page <= 1
            self.next_btn.disabled = self.logs_page >= total_pages

        except Exception as ex:
            self.table_container.content = ft.Text(f"Error al cargar logs: {str(ex)}", color=ERROR)
        self.page.update()

    async def _on_filter_click(self, e):
        self.logs_page = 1
        await self._load_logs()

    async def _prev_page(self, e):
        if self.logs_page > 1:
            self.logs_page -= 1
            await self._load_logs()

    async def _next_page(self, e):
        total_pages = (self.total_logs + self.logs_limit - 1) // self.logs_limit
        if self.logs_page < total_pages:
            self.logs_page += 1
            await self._load_logs()

    def _on_date_from_change(self, e):
        if e.control.value:
            self.f_date_from.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_date_to_change(self, e):
        if e.control.value:
            self.f_date_to.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()
