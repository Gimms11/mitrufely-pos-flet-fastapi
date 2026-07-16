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
from app.utils import format_money



class CajaView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.turno_activo = None
        self.movimientos = []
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
                text="Movimientos",
                icon=ft.Icons.SWAP_HORIZONTAL_CIRCLE,
                content=self._build_movimientos_tab(),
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
            await self._load_movimientos()
        elif self.tabs.selected_index == 2:
            await self._load_turnos_history()
        elif self.tabs.selected_index == 3:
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
            width=300,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            disabled=not has_active_cajas,
        )

        self.saldo_inicial_input = ft.TextField(
            label="Saldo Inicial de Caja (S/.)",
            value="200.00",
            keyboard_type=ft.KeyboardType.NUMBER,
            width=300,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
            disabled=not has_active_cajas,
        )

        self.abrir_error_text = ft.Text(
            "" if has_active_cajas else "No hay cajas físicas activas disponibles. Registre o active una caja en 'Administrar Cajas'.",
            color=ERROR if has_active_cajas else ft.Colors.ORANGE_800,
            size=13,
            weight=ft.FontWeight.BOLD if not has_active_cajas else ft.FontWeight.NORMAL,
        )
        self.abrir_btn = ft.ElevatedButton(
            "Abrir Turno de Caja",
            icon=ft.Icons.PLAY_ARROW,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._abrir_turno, e),
            width=300,
            height=44,
            disabled=not has_active_cajas,
        )

        self.turno_container.content = ft.Column(
            [
                ft.Icon(ft.Icons.NO_SIM, size=48, color=TEXT_SECONDARY),
                ft.Text(
                    "No hay ningún turno de caja abierto",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                    color=TEXT_PRIMARY,
                ),
                ft.Text(
                    "Configure los parámetros iniciales para abrir un turno de operaciones.",
                    color=TEXT_SECONDARY,
                ),
                ft.Container(height=10),
                self.caja_selector,
                self.saldo_inicial_input,
                self.abrir_error_text,
                ft.Container(height=5),
                self.abrir_btn,
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=10,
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
        self.saldo_real_input = ft.TextField(
            label="Arqueo - Saldo Real en Caja (S/.)",
            hint_text="Ingrese el monto físico contado...",
            keyboard_type=ft.KeyboardType.NUMBER,
            width=280,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )
        self.cierre_error_text = ft.Text("", color=ERROR, size=13)
        self.cerrar_btn = ft.ElevatedButton(
            "Cerrar Turno (Realizar Cuadre)",
            icon=ft.Icons.LOCK,
            style=ft.ButtonStyle(bgcolor=ERROR, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._cerrar_turno, e),
            width=280,
            height=44,
        )

        info_cards = ft.Row(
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
                    ft.Colors.BLUE,
                ),
            ],
            spacing=15,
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
                        ft.Container(width=20),
                        ft.Icon(
                            ft.Icons.DASHBOARD_CUSTOMIZE, size=16, color=TEXT_SECONDARY
                        ),
                        ft.Text(f"Caja: {t.get('caja', '')}", color=TEXT_PRIMARY),
                        ft.Container(width=20),
                        ft.Icon(ft.Icons.ACCESS_TIME, size=16, color=TEXT_SECONDARY),
                        ft.Text(f"Abierto el: {f_apertura}", color=TEXT_PRIMARY),
                    ]
                ),
                ft.Divider(height=20),
                info_cards,
                ft.Divider(height=25),
                ft.Row(
                    [
                        ft.Container(
                            expand=True,
                            bgcolor=ft.Colors.WHITE,
                            padding=20,
                            border_radius=12,
                            shadow=ft.BoxShadow(
                                spread_radius=1,
                                blur_radius=10,
                                color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
                            ),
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
                                    ft.Container(height=10),
                                    self.saldo_real_input,
                                    self.cierre_error_text,
                                    ft.Container(height=5),
                                    self.cerrar_btn,
                                ],
                                spacing=8,
                            ),
                        ),
                        ft.Container(width=200),  # spacing spacer
                    ]
                ),
            ],
            scroll=ft.ScrollMode.AUTO,
        )

        self.turno_container.content = details_column
        self.page.update()

    def _create_stat_card(self, title, value, icon, color):
        return ft.Container(
            expand=True,
            bgcolor=ft.Colors.WHITE,
            padding=15,
            border_radius=10,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=5,
                color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
            ),
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(title, size=12, color=TEXT_SECONDARY),
                            ft.Text(
                                value,
                                size=18,
                                weight=ft.FontWeight.BOLD,
                                color=TEXT_PRIMARY,
                            ),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                    ft.Container(
                        padding=8,
                        bgcolor=ft.Colors.with_opacity(0.1, color),
                        border_radius=8,
                        content=ft.Icon(icon, color=color, size=20),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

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
        self.abrir_btn.disabled = True
        self.abrir_error_text.value = ""
        self.page.update()

        caja_id_str = self.caja_selector.value
        saldo_ini_str = (self.saldo_inicial_input.value or "").strip()

        if not caja_id_str or caja_id_str == "-1":
            self.abrir_error_text.value = "Debe seleccionar una caja física activa válida."
            self.abrir_btn.disabled = False
            self.page.update()
            return

        try:
            caja_id = int(caja_id_str)
            saldo_inicial = float(saldo_ini_str)
            if saldo_inicial < 0:
                raise ValueError()
        except ValueError:
            self.abrir_error_text.value = "Saldo inicial debe ser un número positivo."
            self.abrir_btn.disabled = False
            self.page.update()
            return

        payload = {"id_caja": caja_id, "saldo_inicial": saldo_inicial}

        try:
            res = await api_client.post("/caja/abrir", json=payload)
            self._show_toast("Turno de caja abierto correctamente.", SUCCESS)
            await self._load_turno_actual()
        except APIError as ex:
            self.abrir_error_text.value = ex.message
            self.abrir_btn.disabled = False
            self.page.update()
        except Exception:
            self.abrir_error_text.value = "Error al conectar con la API de Caja."
            self.abrir_btn.disabled = False
            self.page.update()

    async def _cerrar_turno(self, e):
        self.cerrar_btn.disabled = True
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
            self.cerrar_btn.disabled = False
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
            self.cerrar_btn.disabled = False
            self.page.update()
        except Exception:
            self.cierre_error_text.value = "Error de conexión con la API de cierre."
            self.cerrar_btn.disabled = False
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
            spacing=8,
            width=320,
            height=200,
        )

        dlg = ft.AlertDialog(
            title=ft.Text("Turno Cerrado Correctamente"),
            content=content,
            actions=[ft.TextButton("Aceptar", on_click=lambda e: self.page.close(dlg))],
        )
        self.page.open(dlg)

    # --- MOVIMIENTOS TAB ---
    def _build_movimientos_tab(self):
        self.mov_tipo = ft.Dropdown(
            label="Tipo",
            value="EGRESO",
            options=[ft.dropdown.Option("INGRESO"), ft.dropdown.Option("EGRESO")],
            width=120,
            border_color=PRIMARY,
        )
        self.mov_monto = ft.TextField(
            label="Monto (S/.)",
            width=120,
            keyboard_type=ft.KeyboardType.NUMBER,
            border_color=PRIMARY,
        )
        self.mov_desc = ft.TextField(
            label="Descripción / Justificación",
            expand=True,
            border_color=PRIMARY,
        )
        self.mov_error = ft.Text("", color=ERROR, size=13)
        self.mov_submit_btn = ft.ElevatedButton(
            "Registrar Movimiento",
            icon=ft.Icons.ADD,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._submit_movimiento, e),
        )

        self.mov_table_container = ft.Container(
            content=ft.Text("Cargando movimientos...", color=TEXT_SECONDARY),
            alignment=ft.alignment.center,
            padding=30,
            expand=True,
        )

        left_form = ft.Container(
            bgcolor=ft.Colors.WHITE,
            border_radius=10,
            padding=15,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=5,
                color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
            ),
            content=ft.Column(
                [
                    ft.Text(
                        "Registrar Movimiento Manual",
                        weight=ft.FontWeight.BOLD,
                        size=15,
                        color=PRIMARY_DARK,
                    ),
                    ft.Text(
                        "Use este formulario para registrar ingresos o egresos directos de efectivo.",
                        size=12,
                        color=TEXT_SECONDARY,
                    ),
                    ft.Container(height=5),
                    ft.Row([self.mov_tipo, self.mov_monto]),
                    self.mov_desc,
                    self.mov_error,
                    ft.Container(height=5),
                    self.mov_submit_btn,
                ],
                spacing=10,
            ),
        )

        right_table = ft.Container(
            bgcolor=ft.Colors.WHITE,
            border_radius=10,
            padding=15,
            expand=True,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=5,
                color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
            ),
            content=ft.Column(
                [
                    ft.Text(
                        "Movimientos del Turno Actual",
                        weight=ft.FontWeight.BOLD,
                        size=15,
                        color=PRIMARY_DARK,
                    ),
                    ft.Divider(height=10),
                    self.mov_table_container,
                ],
                spacing=5,
            ),
        )

        self.movimientos_layout = ft.Row(
            [
                ft.Column([left_form, ft.Container(height=100)], spacing=0),
                right_table,
            ],
            spacing=15,
            expand=True,
        )
        return self.movimientos_layout

    async def _load_movimientos(self):
        if not app_state.turno_abierto:
            self.mov_table_container.content = ft.Text(
                "Se requiere un turno abierto de caja para ver los movimientos.",
                color=ERROR,
            )
            self.mov_submit_btn.disabled = True
            self.page.update()
            return

        self.mov_submit_btn.disabled = False
        self.mov_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        try:
            self.movimientos = await api_client.get("/caja/movimientos")

            if not self.movimientos:
                self.mov_table_container.content = ft.Column(
                    [
                        ft.Icon(
                            ft.Icons.MONETIZATION_ON_OUTLINED,
                            size=32,
                            color=TEXT_SECONDARY,
                        ),
                        ft.Text(
                            "No hay movimientos registrados en este turno.",
                            color=TEXT_SECONDARY,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for m in self.movimientos:
                    tipo = m.get("tipo", "INGRESO")
                    tipo_color = SUCCESS if tipo == "INGRESO" else ERROR
                    prefix = "+" if tipo == "INGRESO" else "-"
                    fecha = m.get("fecha", "")[:16].replace("T", " ")

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(
                                    ft.Text(
                                        tipo,
                                        color=tipo_color,
                                        weight=ft.FontWeight.BOLD,
                                    )
                                ),
                                ft.DataCell(
                                    ft.Text(
                                        f"{prefix}{format_money(m.get('monto'))}",
                                        color=tipo_color,
                                        weight=ft.FontWeight.BOLD,
                                    )
                                ),
                                ft.DataCell(ft.Text(m.get("descripcion") or "-")),
                                ft.DataCell(ft.Text(fecha)),
                            ]
                        )
                    )

                self.mov_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    columns=[
                                        ft.DataColumn(ft.Text("Tipo")),
                                        ft.DataColumn(ft.Text("Monto")),
                                        ft.DataColumn(ft.Text("Descripción")),
                                        ft.DataColumn(ft.Text("Fecha/Hora")),
                                    ],
                                    rows=rows,
                                )
                            ],
                            scroll=ft.ScrollMode.AUTO,
                        )
                    ],
                    expand=True,
                )
                self.mov_table_container.alignment = ft.alignment.top_left
        except Exception as ex:
            self.mov_table_container.content = ft.Text(
                f"Error al cargar movimientos: {str(ex)}", color=ERROR
            )
        self.page.update()

    async def _submit_movimiento(self, e):
        from app.widgets.forms import validate_money, validate_required, mark_field_error, clear_field, mark_field_ok

        # Limpiar errores previos
        self.mov_error.value = ""
        clear_field(self.mov_monto, self.mov_error)
        clear_field(self.mov_desc, self.mov_error)
        self.page.update()

        tipo = self.mov_tipo.value or "EGRESO"

        # Validar monto
        monto, err_monto = validate_money(self.mov_monto.value or "", "El monto")
        if err_monto:
            mark_field_error(self.mov_monto, err_monto, self.mov_error)
            self.page.update()
            return

        # Validar descripcion
        desc, err_desc = validate_required(self.mov_desc.value or "", "La descripción")
        if err_desc:
            mark_field_error(self.mov_desc, err_desc, self.mov_error)
            self.page.update()
            return

        mark_field_ok(self.mov_monto)
        mark_field_ok(self.mov_desc)

        payload = {
            "tipo": tipo,
            "monto": monto,
            "descripcion": desc,
        }

        self.mov_submit_btn.disabled = True
        self.page.update()

        try:
            await api_client.post("/caja/movimientos", json=payload)
            self._show_toast("Movimiento registrado con éxito.", SUCCESS)
            self.mov_monto.value = ""
            self.mov_desc.value = ""
            clear_field(self.mov_monto, self.mov_error)
            clear_field(self.mov_desc, self.mov_error)
            await self._load_movimientos()
        except APIError as ex:
            self.mov_error.value = ex.message
        except Exception:
            self.mov_error.value = "Error al conectar con el servidor."
        finally:
            self.mov_submit_btn.disabled = False
            self.page.update()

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
        self.hist_filter_btn = ft.ElevatedButton(
            "Filtrar",
            icon=ft.Icons.FILTER_ALT,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=self._on_filter_turnos,
            height=48,
            col={"xs": 12, "sm": 6, "md": 2},
        )

        self.hist_table_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=50,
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
                ft.Container(height=10),
                ft.Container(
                    content=ft.ResponsiveRow(
                        [
                            self.hist_user_id,
                            self.hist_estado,
                            self.hist_date,
                            self.hist_filter_btn,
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
                    content=self.hist_table_container,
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
                        )
                    ],
                    expand=True,
                )
                self.hist_table_container.alignment = ft.alignment.top_left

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
            spacing=8,
            width=320,
            height=240,
        )

        dlg = ft.AlertDialog(
            title=ft.Text("Detalles de Arqueo"),
            content=content,
            actions=[ft.TextButton("Cerrar", on_click=lambda e: self.page.close(dlg))],
        )
        self.page.open(dlg)

    async def _on_filter_turnos(self, e):
        self.turnos_page = 1
        await self._load_turnos_history()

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
        self.new_caja_name = ft.TextField(
            label="Nombre de la nueva caja",
            hint_text="Ej. Caja Secundaria, Caja Eventos...",
            width=300,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )
        self.add_caja_error = ft.Text("", color=ERROR, size=13)
        self.add_caja_btn = ft.ElevatedButton(
            "Crear Caja",
            icon=ft.Icons.ADD,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._create_new_caja, e),
            height=44,
        )

        self.admin_cajas_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            padding=30,
            expand=True,
        )

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Text("Registrar Nueva Caja Física", size=16, weight=ft.FontWeight.BOLD),
                ft.Row(
                    [
                        self.new_caja_name,
                        self.add_caja_btn,
                    ],
                    spacing=10,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                self.add_caja_error,
                ft.Divider(height=20),
                ft.Text("Listado de Cajas", size=16, weight=ft.FontWeight.BOLD),
                ft.Container(
                    content=self.admin_cajas_container,
                    expand=True,
                    bgcolor=SURFACE,
                    border_radius=12,
                    padding=10,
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
                        ft.DataTable(
                            columns=[
                                ft.DataColumn(ft.Text("ID")),
                                ft.DataColumn(ft.Text("Nombre de Caja")),
                                ft.DataColumn(ft.Text("Estado")),
                                ft.DataColumn(ft.Text("Acción")),
                            ],
                            rows=rows,
                        )
                    ],
                    expand=True,
                )
        except Exception as ex:
            self.admin_cajas_container.content = ft.Text(f"Error al cargar cajas: {str(ex)}", color=ERROR)
        self.page.update()

    async def _create_new_caja(self, e):
        self.add_caja_btn.disabled = True
        self.add_caja_error.value = ""
        self.page.update()

        name = (self.new_caja_name.value or "").strip()
        if not name:
            self.add_caja_error.value = "El nombre de la caja no puede estar vacío."
            self.add_caja_btn.disabled = False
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

        self.add_caja_btn.disabled = False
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
