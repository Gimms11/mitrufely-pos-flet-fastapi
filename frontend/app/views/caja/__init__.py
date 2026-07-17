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
    BURGUNDY,
    BONE,
    RADIUS_MD,
    SP_2,
    SP_3,
    SP_4,
    SP_5,
    ELEVATION_1,
)
from app.components import StatCard
from app.ui.inputs import FormField, MoneyField
from app.ui.buttons import PrimaryButton, GhostButton, DestructiveButton
import datetime
from app.utils import format_money



class CajaView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.turno_activo = None
        self.cajas_list = []

        # History
        self.turnos_hist = []
        self.total_turnos = 0
        self.turnos_page = 1
        self.turnos_limit = 10

    def build(self):
        tabs_list = [
            ft.Tab(
                text="Turno Activo",
                icon=ft.Icons.ACCOUNT_BALANCE_WALLET,
                content=self._build_turno_tab(),
            ),
            ft.Tab(
                text="Historial de Turnos",
                icon=ft.Icons.HISTORY,
                content=self._build_history_tab(),
            ),
        ]

        is_admin = (app_state.user_role or "cajero").lower() == "admin"
        if is_admin:
            tabs_list.append(
                ft.Tab(
                    text="Administrar Cajas",
                    icon=ft.Icons.SETTINGS,
                    content=self._build_admin_cajas_tab(),
                )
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
        await self._load_turno_actual()

    async def _on_tab_change(self, e):
        if self.tabs.selected_index == 0:
            await self._load_turno_actual()
        elif self.tabs.selected_index == 1:
            await self._load_turnos_history()
        elif self.tabs.selected_index == 2:
            await self._load_all_cajas()

    async def _load_turno_actual(self):
        self.turno_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        try:
            res = await api_client.get("/caja/turno-actual")
            self.turno_activo = res
            app_state.turno_abierto = True
            app_state.turno_id = res.get("id_turno")
            self._render_active_turno()
        except APIError as ex:
            if ex.status_code == 404:
                self.turno_activo = None
                app_state.turno_abierto = False
                app_state.turno_id = None
                try:
                    self.cajas_list = await api_client.get("/caja/")
                except Exception:
                    self.cajas_list = []
                self._render_closed_turno()
            else:
                self._show_error_state(f"Error al cargar turno: {ex.message}")
        except Exception as ex:
            self._show_error_state(f"Error de conexión: {str(ex)}")
        finally:
            try:
                if hasattr(self.page, "topbar") and self.page.topbar:
                    self.page.topbar.refresh_turno_status()
            except Exception:
                pass

    # --- RENDERS FOR TURNO TAB ---
    def _build_turno_tab(self):
        self.turno_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            expand=True,
        )
        return self.turno_container

    def _render_closed_turno(self):
        options = []
        for c in self.cajas_list:
            options.append(ft.dropdown.Option(str(c["id_caja"]), f"{c['nombre']} (ID: {c['id_caja']})"))
        
        has_active_cajas = len(options) > 0
        if not has_active_cajas:
            options.append(ft.dropdown.Option("-1", "Sin cajas disponibles"))

        self.caja_selector = ft.Dropdown(
            label="Seleccionar Caja",
            value=options[0].key,
            options=options,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            disabled=not has_active_cajas,
        )

        self.saldo_inicial_input = MoneyField(
            label="Saldo Inicial de Caja (S/.)",
            value="200.00",
        )
        self.saldo_inicial_input.disabled = not has_active_cajas

        self.abrir_error_text = ft.Text(
            "" if has_active_cajas else "No hay cajas físicas activas disponibles. Registre o active una caja en 'Administrar Cajas'.",
            color=ERROR if has_active_cajas else WARNING,
            size=13,
            weight=ft.FontWeight.BOLD if not has_active_cajas else ft.FontWeight.NORMAL,
        )
        self.abrir_btn = PrimaryButton(
            "Abrir Turno de Caja",
            icon=ft.Icons.PLAY_ARROW,
            on_click=lambda e: self.page.run_task(self._abrir_turno, e),
            disabled=not has_active_cajas,
        )

        form = ft.Column(
            [
                ft.Icon(ft.Icons.NO_SIM, size=48, color=TEXT_SECONDARY),
                ft.Text(
                    "No hay ningún turno de caja abierto",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_PRIMARY,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Text(
                    "Configure los parámetros iniciales para abrir un turno de operaciones.",
                    color=TEXT_SECONDARY,
                    text_align=ft.TextAlign.CENTER,
                ),
                ft.Container(height=SP_2),
                self.caja_selector,
                self.saldo_inicial_input,
                self.abrir_error_text,
                self.abrir_btn,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=SP_3,
            width=420,
        )

        self.turno_container.content = ft.Container(
            content=form,
            alignment=ft.alignment.center,
            expand=True,
            padding=SP_4,
        )
        self.page.update()

    def _render_active_turno(self):
        t = self.turno_activo
        f_apertura = t.get("fecha_apertura", "")[:19].replace("T", " ")

        sal_ini = t.get("saldo_inicial")
        tot_ing = t.get("total_ingresos")
        tot_egr = t.get("total_egresos")
        sal_esp = t.get("saldo_esperado")

        # closing inputs
        self.saldo_real_input = MoneyField(
            label="Arqueo - Saldo Real en Caja (S/.)",
            hint="Ingrese el monto físico contado...",
        )
        self.cierre_error_text = ft.Text("", color=ERROR, size=13)
        self.cerrar_btn = DestructiveButton(
            "Cerrar Turno (Realizar Cuadre)",
            icon=ft.Icons.LOCK,
            on_click=lambda e: self.page.run_task(self._cerrar_turno, e),
        )

        info_cards = ft.ResponsiveRow(
            [
                self._create_stat_card(
                    "Saldo Inicial",
                    format_money(sal_ini),
                    ft.Icons.KEYBOARD_TAB,
                    PRIMARY,
                ),
                self._create_stat_card(
                    "Ingresos del Turno",
                    format_money(tot_ing),
                    ft.Icons.ARROW_UPWARD,
                    SUCCESS,
                ),
                self._create_stat_card(
                    "Egresos del Turno",
                    format_money(tot_egr),
                    ft.Icons.ARROW_DOWNWARD,
                    ERROR,
                ),
                self._create_stat_card(
                    "Saldo Esperado",
                    format_money(sal_esp),
                    ft.Icons.MONETIZATION_ON,
                    BURGUNDY,
                ),
            ],
            spacing=SP_4,
            run_spacing=SP_4,
        )

        details_column = ft.Column(
            [
                ft.Text(
                    f"Turno de Caja Activo #{t['id_turno']}",
                    size=20,
                    weight=ft.FontWeight.BOLD,
                    color=PRIMARY_DARK,
                ),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.PERSON, size=16, color=TEXT_SECONDARY),
                        ft.Text(f"Cajero: {t.get('usuario', '')}", color=TEXT_PRIMARY),
                    ],
                    spacing=SP_2,
                ),
                ft.Row(
                    [
                        ft.Icon(
                            ft.Icons.DASHBOARD_CUSTOMIZE, size=16, color=TEXT_SECONDARY
                        ),
                        ft.Text(f"Caja: {t.get('caja', '')}", color=TEXT_PRIMARY),
                    ],
                    spacing=SP_2,
                ),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.ACCESS_TIME, size=16, color=TEXT_SECONDARY),
                        ft.Text(f"Abierto el: {f_apertura}", color=TEXT_PRIMARY),
                    ],
                    spacing=SP_2,
                ),
                ft.Divider(height=20),
                info_cards,
                ft.Divider(height=25),
                ft.Container(
                    bgcolor=BONE,
                    padding=SP_5,
                    border_radius=RADIUS_MD,
                    shadow=ELEVATION_1,
                    content=ft.Column(
                        [
                            ft.Text(
                                "Cierre y Arqueo de Caja",
                                size=16,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY,
                            ),
                            ft.Text(
                                "Cuente el dinero físico disponible en la caja e ingrese el total para realizar el cuadre final.",
                                size=13,
                                color=TEXT_SECONDARY,
                            ),
                            self.saldo_real_input,
                            self.cierre_error_text,
                            self.cerrar_btn,
                        ],
                        spacing=SP_2,
                    ),
                ),
            ],
            scroll=ft.ScrollMode.AUTO,
        )

        self.turno_container.content = details_column
        self.page.update()

    def _create_stat_card(self, title, value, icon, color, subtext=""):
        return StatCard(title=title, value=value, subtext=subtext, icon=icon, color=color)

    def _show_error_state(self, message):
        self.turno_container.content = ft.Column(
            [
                ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=ERROR),
                ft.Text(message, color=ERROR, size=14),
                ft.ElevatedButton(
                    "Reintentar",
                    on_click=lambda e: self.page.run_task(self._load_turno_actual),
                ),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        )
        self.page.update()

    # --- APERTURA / CIERRE HANDLERS ---
    async def _abrir_turno(self, e):
        self.abrir_btn.set_loading(True)
        self.abrir_error_text.value = ""
        self.page.update()

        caja_id_str = self.caja_selector.value
        saldo_ini_str = (self.saldo_inicial_input.value or "").strip()

        if not caja_id_str or caja_id_str == "-1":
            self.abrir_error_text.value = "Debe seleccionar una caja física activa válida."
            self.abrir_btn.set_loading(False)
            self.page.update()
            return

        try:
            caja_id = int(caja_id_str)
            saldo_inicial = float(saldo_ini_str)
            if saldo_inicial < 0:
                raise ValueError()
        except ValueError:
            self.abrir_error_text.value = "Saldo inicial debe ser un número positivo."
            self.abrir_btn.set_loading(False)
            self.page.update()
            return

        payload = {"id_caja": caja_id, "saldo_inicial": saldo_inicial}

        try:
            res = await api_client.post("/caja/abrir", json=payload)
            self._show_toast("Turno de caja abierto correctamente.", SUCCESS)
            await self._load_turno_actual()
        except APIError as ex:
            self.abrir_error_text.value = ex.message
            self.abrir_btn.set_loading(False)
            self.page.update()
        except Exception:
            self.abrir_error_text.value = "Error al conectar con la API de Caja."
            self.abrir_btn.set_loading(False)
            self.page.update()

    async def _cerrar_turno(self, e):
        self.cerrar_btn.set_loading(True)
        self.cierre_error_text.value = ""
        self.page.update()

        saldo_real_str = (self.saldo_real_input.value or "").strip()
        try:
            saldo_real = float(saldo_real_str)
            if saldo_real < 0:
                raise ValueError()
        except ValueError:
            self.cierre_error_text.value = (
                "Ingrese un saldo final real válido y positivo."
            )
            self.cerrar_btn.set_loading(False)
            self.page.update()
            return

        payload = {"saldo_final_real": saldo_real}

        try:
            res = await api_client.put("/caja/cerrar", json=payload)
            # Show summary dialog
            self._show_cierre_cuadre_dialog(res)
            # reload
            await self._load_turno_actual()
        except APIError as ex:
            self.cierre_error_text.value = ex.message
            self.cerrar_btn.set_loading(False)
            self.page.update()
        except Exception:
            self.cierre_error_text.value = "Error de conexión con la API de cierre."
            self.cerrar_btn.set_loading(False)
            self.page.update()

    def _show_cierre_cuadre_dialog(self, shift):
        diff = float(shift.get("diferencia") or 0.0)

        if diff == 0.0:
            diff_color = SUCCESS
            diff_label = "CUADRE PERFECTO"
        elif diff > 0.0:
            diff_color = WARNING
            diff_label = f"SOBRANTE ({format_money(diff)})"
        else:
            diff_color = ERROR
            diff_label = f"FALTANTE ({format_money(abs(diff))})"

        sal_ini = shift.get("saldo_inicial")
        tot_ing = shift.get("total_ingresos")
        tot_egr = shift.get("total_egresos")
        sal_esp = shift.get("saldo_esperado")
        sal_rea = shift.get("saldo_final_real")

        content = ft.Column(
            [
                ft.Text(
                    "Resumen del Cuadre de Caja:", weight=ft.FontWeight.BOLD, size=14
                ),
                ft.Divider(height=10),
                ft.Row(
                    [ft.Text("Saldo Inicial:"), ft.Text(format_money(sal_ini))],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [ft.Text("Total Ingresos:"), ft.Text(format_money(tot_ing))],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [ft.Text("Total Egresos:"), ft.Text(format_money(tot_egr))],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [ft.Text("Saldo Esperado:"), ft.Text(format_money(sal_esp))],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [
                        ft.Text("Saldo Real Contado:"),
                        ft.Text(format_money(sal_rea), weight=ft.FontWeight.BOLD),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Divider(height=10),
                ft.Row(
                    [
                        ft.Text("Diferencia / Resultado:", weight=ft.FontWeight.BOLD),
                        ft.Text(
                            diff_label, color=diff_color, weight=ft.FontWeight.BOLD
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            spacing=SP_2,
            width=380,
            tight=True,
        )

        dlg = ft.AlertDialog(
            title=ft.Text("Turno Cerrado Correctamente"),
            content=content,
            actions=[ft.TextButton("Aceptar", on_click=lambda e: self.page.close(dlg))],
        )
        self.page.open(dlg)

    # --- HISTORY TAB ---
    def _build_history_tab(self):
        self.hist_picker_date = ft.DatePicker(
            on_change=self._on_hist_date_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2030, 12, 31),
            value=datetime.datetime.now(),
        )
        self.page.overlay.append(self.hist_picker_date)

        self.hist_user_id = ft.TextField(
            label="Cajero ID",
            border_color=PRIMARY,
            col={"xs": 12, "sm": 4, "md": 3},
        )
        self.hist_estado = ft.Dropdown(
            label="Estado",
            value="ALL",
            options=[
                ft.dropdown.Option("ALL", "Todos"),
                ft.dropdown.Option("ABIERTO"),
                ft.dropdown.Option("CERRADO"),
            ],
            border_color=PRIMARY,
            col={"xs": 12, "sm": 4, "md": 3},
        )
        self.hist_date = ft.TextField(
            label="Fecha",
            border_color=PRIMARY,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.hist_picker_date),
            col={"xs": 12, "sm": 4, "md": 4},
        )
        self.hist_filter_btn = PrimaryButton(
            "Filtrar",
            icon=ft.Icons.FILTER_ALT,
            on_click=self._on_filter_turnos,
        )
        self.hist_filter_btn.col = {"xs": 12, "sm": 6, "md": 2}

        self.hist_table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=SP_5,
            expand=True,
        )

        self.hist_prev_btn = ft.IconButton(
            ft.Icons.ARROW_BACK, on_click=self._prev_turnos_page
        )
        self.hist_next_btn = ft.IconButton(
            ft.Icons.ARROW_FORWARD, on_click=self._next_turnos_page
        )
        self.hist_page_indicator = ft.Text("Página 1", size=13, color=TEXT_SECONDARY)

        return ft.Column(
            [
                ft.Container(height=SP_2),
                ft.Container(
                    content=ft.ResponsiveRow(
                        [
                            self.hist_user_id,
                            self.hist_estado,
                            self.hist_date,
                            self.hist_filter_btn,
                        ],
                        spacing=SP_2, run_spacing=SP_2,
                    ),
                    bgcolor=SURFACE,
                    border_radius=RADIUS_MD,
                    padding=SP_4,
                    shadow=ELEVATION_1,
                ),
                ft.Container(height=SP_2),
                ft.Container(
                    content=self.hist_table_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=RADIUS_MD,
                    padding=SP_3,
                    shadow=ELEVATION_1,
                ),
                ft.Row(
                    [
                        self.hist_prev_btn,
                        self.hist_page_indicator,
                        self.hist_next_btn,
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=SP_2,
                ),
            ],
            expand=True,
        )

    async def _load_turnos_history(self):
        self.hist_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        params = {
            "pagina": self.turnos_page,
            "limite": self.turnos_limit,
        }

        uid = (self.hist_user_id.value or "").strip()
        state = self.hist_estado.value
        f = (self.hist_date.value or "").strip()

        if uid:
            try:
                params["id_usuario"] = int(uid)
            except ValueError:
                pass
        if state and state != "ALL":
            params["estado"] = state
        if f:
            params["fecha"] = f

        try:
            res = await api_client.get("/caja/turnos", params=params)
            self.turnos_hist = res.get("items", [])
            self.total_turnos = res.get("total", 0)

            if not self.turnos_hist:
                self.hist_table_container.content = ft.Column(
                    [
                        ft.Icon(
                            ft.Icons.HISTORY_TOGGLE_OFF, size=48, color=TEXT_SECONDARY
                        ),
                        ft.Text(
                            "No se encontraron registros de turnos de caja.",
                            color=TEXT_SECONDARY,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for t in self.turnos_hist:
                    st = t.get("estado", "CERRADO")
                    st_color = SUCCESS if st == "ABIERTO" else TEXT_SECONDARY
                    f_ap = t.get("fecha_apertura", "")[:16].replace("T", " ")
                    f_ci = (
                        t.get("fecha_cierre", "")[:16].replace("T", " ")
                        if t.get("fecha_cierre")
                        else "-"
                    )

                    def make_detail_handler(t_data):
                        return lambda e: self._show_historical_turno_details(t_data)

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"#{t['id_turno']}")),
                                ft.DataCell(ft.Text(t.get("caja") or "-")),
                                ft.DataCell(ft.Text(t.get("usuario") or "-")),
                                ft.DataCell(ft.Text(f_ap)),
                                ft.DataCell(ft.Text(f_ci)),
                                ft.DataCell(
                                    ft.Text(format_money(t.get('saldo_inicial')))
                                ),
                                ft.DataCell(
                                    ft.Text(
                                        format_money(t.get('saldo_final_real'))
                                        if t.get("saldo_final_real") is not None
                                        else "-"
                                    )
                                ),
                                ft.DataCell(
                                    ft.Text(
                                        st, color=st_color, weight=ft.FontWeight.BOLD
                                    )
                                ),
                                ft.DataCell(
                                    ft.IconButton(
                                        ft.Icons.ZOOM_IN,
                                        icon_color=PRIMARY,
                                        on_click=make_detail_handler(t),
                                        tooltip="Ver Arqueo",
                                    )
                                ),
                            ]
                        )
                    )

                self.hist_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    expand=True,
                                    columns=[
                                        ft.DataColumn(ft.Text("Turno")),
                                        ft.DataColumn(ft.Text("Caja")),
                                        ft.DataColumn(ft.Text("Cajero")),
                                        ft.DataColumn(ft.Text("Apertura")),
                                        ft.DataColumn(ft.Text("Cierre")),
                                        ft.DataColumn(ft.Text("S. Inicial")),
                                        ft.DataColumn(ft.Text("S. Real")),
                                        ft.DataColumn(ft.Text("Estado")),
                                        ft.DataColumn(ft.Text("Ver")),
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
                self.hist_table_container.alignment = ft.alignment.top_center

            # update pagination
            total_pages = max(
                1, (self.total_turnos + self.turnos_limit - 1) // self.turnos_limit
            )
            self.hist_page_indicator.value = f"Página {self.turnos_page} de {total_pages} (Total: {self.total_turnos})"
            self.hist_prev_btn.disabled = self.turnos_page <= 1
            self.hist_next_btn.disabled = self.turnos_page >= total_pages

        except Exception as ex:
            self.hist_table_container.content = ft.Text(
                f"Error al cargar turnos: {str(ex)}", color=ERROR
            )
        self.page.update()

    def _show_historical_turno_details(self, t):
        sal_ini = t.get("saldo_inicial")
        tot_ing = t.get("total_ingresos")
        tot_egr = t.get("total_egresos")
        sal_esp = t.get("saldo_esperado")
        sal_rea = t.get("saldo_final_real")
        diff = float(t.get("diferencia") or 0.0)

        if diff == 0.0:
            diff_color = SUCCESS
            diff_label = "SIN DISCREPANCIA (S/. 0.00)"
        elif diff > 0.0:
            diff_color = WARNING
            diff_label = f"SOBRANTE ({format_money(diff)})"
        else:
            diff_color = ERROR
            diff_label = f"FALTANTE ({format_money(abs(diff))})"

        content = ft.Column(
            [
                ft.Text(
                    f"Detalle Completo - Turno #{t['id_turno']}",
                    size=14,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text(f"Cajero: {t.get('usuario', '')}"),
                ft.Text(f"Caja: {t.get('caja', '')}"),
                ft.Divider(height=10),
                ft.Row(
                    [ft.Text("Saldo Inicial:"), ft.Text(format_money(sal_ini))],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [ft.Text("Ingresos:"), ft.Text(format_money(tot_ing))],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [ft.Text("Egresos:"), ft.Text(format_money(tot_egr))],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [ft.Text("Saldo Esperado:"), ft.Text(format_money(sal_esp))],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Row(
                    [
                        ft.Text("Saldo Real Contado:"),
                        ft.Text(format_money(sal_rea), weight=ft.FontWeight.BOLD),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Divider(height=10),
                ft.Row(
                    [
                        ft.Text("Discrepancia:", weight=ft.FontWeight.BOLD),
                        ft.Text(
                            diff_label, color=diff_color, weight=ft.FontWeight.BOLD
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            spacing=SP_2,
            width=380,
            tight=True,
        )

        dlg = ft.AlertDialog(
            title=ft.Text("Detalles de Arqueo"),
            content=content,
            actions=[ft.TextButton("Cerrar", on_click=lambda e: self.page.close(dlg))],
        )
        self.page.open(dlg)

    async def _on_filter_turnos(self, e):
        self.hist_filter_btn.set_loading(True)
        self.page.update()
        self.turnos_page = 1
        await self._load_turnos_history()
        self.hist_filter_btn.set_loading(False)
        self.page.update()

    async def _prev_turnos_page(self, e):
        if self.turnos_page > 1:
            self.turnos_page -= 1
            await self._load_turnos_history()

    async def _next_turnos_page(self, e):
        total_pages = (self.total_turnos + self.turnos_limit - 1) // self.turnos_limit
        if self.turnos_page < total_pages:
            self.turnos_page += 1
            await self._load_turnos_history()

    # --- TOAST HELPER ---
    def _show_toast(self, text, color):
        from app.widgets.notify import notify_by_color
        notify_by_color(self.page, text, color)

    # --- ADMIN CAJAS TAB & METHODS ---
    def _build_admin_cajas_tab(self):
        self.new_caja_name = FormField(
            label="Nombre de la nueva caja",
            hint="Ej. Caja Secundaria, Caja Eventos...",
        )
        self.new_caja_name.expand = True
        self.add_caja_error = ft.Text("", color=ERROR, size=13)
        self.add_caja_btn = PrimaryButton(
            "Crear Caja",
            icon=ft.Icons.ADD,
            on_click=lambda e: self.page.run_task(self._create_new_caja, e),
        )

        self.admin_cajas_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=SP_5,
            expand=True,
        )

        return ft.Column(
            [
                ft.Container(height=SP_2),
                ft.Text("Registrar Nueva Caja Física", size=16, weight=ft.FontWeight.BOLD, color=PRIMARY_DARK),
                ft.Row(
                    [
                        self.new_caja_name,
                        self.add_caja_btn,
                    ],
                    spacing=SP_2,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                self.add_caja_error,
                ft.Divider(height=20),
                ft.Text("Listado de Cajas", size=16, weight=ft.FontWeight.BOLD, color=PRIMARY_DARK),
                ft.Container(
                    content=self.admin_cajas_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=RADIUS_MD,
                    padding=SP_3,
                ),
            ],
            expand=True,
        )

    async def _load_all_cajas(self):
        self.admin_cajas_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        try:
            res = await api_client.get("/caja/", params={"solo_activas": False})

            if not res:
                self.admin_cajas_container.content = ft.Text("No se encontraron cajas registradas.", color=TEXT_SECONDARY)
            else:
                rows = []
                for c in res:
                    c_id = c["id_caja"]
                    status = "ACTIVO" if c["estado"] else "INACTIVO"
                    status_color = SUCCESS if c["estado"] else ERROR
                    btn_text = "Desactivar" if c["estado"] else "Activar"
                    btn_icon = ft.Icons.BLOCK if c["estado"] else ft.Icons.CHECK
                    btn_color = ERROR if c["estado"] else SUCCESS

                    def make_toggle_handler(box_id):
                        return lambda e: self.page.run_task(self._toggle_caja, box_id)

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(f"#{c_id}")),
                                ft.DataCell(ft.Text(c["nombre"])),
                                ft.DataCell(ft.Text(status, color=status_color, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(
                                    ft.TextButton(
                                        btn_text,
                                        icon=btn_icon,
                                        icon_color=btn_color,
                                        style=ft.ButtonStyle(color=btn_color),
                                        on_click=make_toggle_handler(c_id),
                                    )
                                ),
                            ]
                        )
                    )

                self.admin_cajas_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    expand=True,
                                    columns=[
                                        ft.DataColumn(ft.Text("ID")),
                                        ft.DataColumn(ft.Text("Nombre de Caja")),
                                        ft.DataColumn(ft.Text("Estado")),
                                        ft.DataColumn(ft.Text("Acción")),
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
                self.admin_cajas_container.alignment = ft.alignment.top_center
        except Exception as ex:
            self.admin_cajas_container.content = ft.Text(f"Error al cargar cajas: {str(ex)}", color=ERROR)
        self.page.update()

    async def _create_new_caja(self, e):
        self.add_caja_btn.set_loading(True)
        self.add_caja_error.value = ""
        self.page.update()

        name = (self.new_caja_name.value or "").strip()
        if not name:
            self.add_caja_error.value = "El nombre de la caja no puede estar vacío."
            self.add_caja_btn.set_loading(False)
            self.page.update()
            return

        try:
            await api_client.post("/caja/", json={"nombre": name})
            self.new_caja_name.value = ""
            self._show_toast("Caja creada exitosamente.", SUCCESS)
            await self._load_all_cajas()
        except APIError as ex:
            self.add_caja_error.value = ex.message
        except Exception as ex:
            self.add_caja_error.value = f"Error al conectar con la API: {str(ex)}"

        self.add_caja_btn.set_loading(False)
        self.page.update()

    async def _toggle_caja(self, box_id):
        try:
            await api_client.put(f"/caja/{box_id}/toggle")
            self._show_toast("Estado de caja actualizado.", SUCCESS)
            await self._load_all_cajas()
        except APIError as ex:
            self._show_toast(ex.message, ERROR)
        except Exception as ex:
            self._show_toast(f"Error de conexión: {str(ex)}", ERROR)

    def _on_hist_date_change(self, e):
        if e.control.value:
            self.hist_date.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()
