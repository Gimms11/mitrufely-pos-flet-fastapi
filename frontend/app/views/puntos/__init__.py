import flet as ft
from app.services.api_client import api_client, APIError
from app.stores.app_state import app_state
from app.design_system import (
    BURGUNDY as PRIMARY,
    BURGUNDY_DARK as PRIMARY_DARK,
    BONE,
    INK as TEXT_PRIMARY,
    INK_500 as TEXT_SECONDARY,
    SUCCESS,
    ERROR,
    GOLD,
    RADIUS_MD,
    ELEVATION_1,
)
from app.components import SweetCoinBadge
from app.ui.inputs import FormField, IntField
from app.ui.buttons import PrimaryButton, GhostButton, DestructiveButton
import datetime

class PuntosView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.promociones = []
        
        # Reward Config
        self.config_data = {}
        
        # Client Points
        self.clients = []
        self.selected_client_points = None

    def build(self):
        # Tabs base
        tabs_list = []
        
        # Only admin role can see Rewards Config
        is_admin = (app_state.user_role or "").lower() == "admin"
        if is_admin:
            tabs_list.append(ft.Tab(text="Configuración Recompensas", icon=ft.Icons.SETTINGS, content=self._build_config_tab()))
            
        tabs_list.append(ft.Tab(text="Consulta de Puntos", icon=ft.Icons.CARD_GIFTCARD, content=self._build_consulta_tab()))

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
        is_admin = (app_state.user_role or "").lower() == "admin"
        if is_admin:
            await self._load_config()
        else:
            await self._load_clients_list()

    async def _on_tab_change(self, e):
        # Tab content load triggers
        is_admin = (app_state.user_role or "").lower() == "admin"
        idx = self.tabs.selected_index
        
        if is_admin:
            if idx == 0:
                await self._load_config()
            else:
                await self._load_clients_list()
        else:
            await self._load_clients_list()

    # --- PROMOCIONES TAB ---
    def _build_promociones_tab(self):
        self.new_promo_btn = PrimaryButton(
            "Nueva Promoción",
            icon=ft.Icons.ADD,
            on_click=self._open_new_promo_modal,
        )
        self.new_promo_btn.visible = (app_state.user_role or "").lower() == "admin"

        self.promo_table_container = ft.Container(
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
                        ft.Text("Promociones y Descuentos", size=18, weight=ft.FontWeight.BOLD),
                        self.new_promo_btn,
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                ft.Container(height=10),
                ft.Container(
                    content=self.promo_table_container,
                    expand=True,
                    bgcolor=BONE,
                    border_radius=RADIUS_MD,
                    padding=10,
                    shadow=ELEVATION_1,
                ),
            ],
            expand=True,
        )

    async def _load_promociones(self):
        self.promo_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        try:
            # fetch promos (by default admins and cashiers see all)
            self.promociones = await api_client.get("/promociones/")
            
            if not self.promociones:
                self.promo_table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.LOCAL_OFFER_OUTLINED, size=48, color=TEXT_SECONDARY),
                        ft.Text("No hay promociones registradas.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                is_admin = (app_state.user_role or "").lower() == "admin"
                
                for p in self.promociones:
                    p_id = p["id_promocion"]
                    estado = p.get("estado", True)
                    estado_label = "ACTIVO" if estado else "INACTIVO"
                    estado_color = SUCCESS if estado else TEXT_SECONDARY
                    f_ini = p.get("fecha_inicio", "")[:10]
                    f_fin = p.get("fecha_fin", "")[:10]
                    desc_pct = p.get("porcentaje_descuento", 0.0)

                    def make_edit_handler(promo_data):
                        return lambda e: self._open_edit_promo_modal(promo_data)

                    def make_delete_handler(promo_idx):
                        return lambda e: self.page.run_task(self._confirm_disable_promo, promo_idx)

                    actions_row = ft.Row(spacing=0)
                    if is_admin:
                        actions_row.controls.extend(
                            [
                                ft.IconButton(ft.Icons.EDIT, icon_color=PRIMARY, on_click=make_edit_handler(p), tooltip="Editar"),
                                ft.IconButton(ft.Icons.DELETE, icon_color=ERROR, on_click=make_delete_handler(p_id), tooltip="Desactivar", disabled=not estado),
                            ]
                        )

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(p.get("nombre") or "-")),
                                ft.DataCell(ft.Text(f"{desc_pct:.1f}%")),
                                ft.DataCell(ft.Text(f"{p.get('costo_puntos', 0)} pts")),
                                ft.DataCell(ft.Text(f_ini)),
                                ft.DataCell(ft.Text(f_fin)),
                                ft.DataCell(ft.Text(estado_label, color=estado_color, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(actions_row),
                            ]
                        )
                    )

                self.promo_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    expand=True,
                                    columns=[
                                        ft.DataColumn(ft.Text("Promoción")),
                                        ft.DataColumn(ft.Text("Descuento")),
                                        ft.DataColumn(ft.Text("Costo Puntos")),
                                        ft.DataColumn(ft.Text("Inicio")),
                                        ft.DataColumn(ft.Text("Vencimiento")),
                                        ft.DataColumn(ft.Text("Estado")),
                                        ft.DataColumn(ft.Text("Acciones")),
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
                self.promo_table_container.alignment = ft.alignment.top_center
        except Exception as ex:
            self.promo_table_container.content = ft.Text(f"Error al cargar promociones: {str(ex)}", color=ERROR)
        self.page.update()

    def _open_new_promo_modal(self, e):
        self._show_promo_dialog(None)

    def _open_edit_promo_modal(self, promo):
        self._show_promo_dialog(promo)

    def _show_promo_dialog(self, data):
        is_edit = data is not None
        
        self.dlg_p_nombre = ft.TextField(
            label="Nombre de la Promoción",
            value=data.get("nombre", "") if is_edit else "",
            border_color=PRIMARY,
        )
        self.dlg_p_pct = ft.TextField(
            label="Porcentaje Descuento (%)",
            value=str(data.get("porcentaje_descuento", 10.0)) if is_edit else "10.0",
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        self.dlg_p_costo = ft.TextField(
            label="Costo en Puntos",
            value=str(data.get("costo_puntos", 100)) if is_edit else "100",
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        today = datetime.date.today()
        default_ini_dt = datetime.datetime.combine(today, datetime.time.min)
        default_fin_dt = datetime.datetime.combine(today + datetime.timedelta(days=30), datetime.time.min)

        self.dlg_pini_picker = ft.DatePicker(
            on_change=self._on_pini_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2035, 12, 31),
            value=default_ini_dt,
        )
        self.dlg_pfin_picker = ft.DatePicker(
            on_change=self._on_pfin_change,
            first_date=datetime.datetime(2020, 1, 1),
            last_date=datetime.datetime(2035, 12, 31),
            value=default_fin_dt,
        )
        self.page.overlay.append(self.dlg_pini_picker)
        self.page.overlay.append(self.dlg_pfin_picker)

        ini_val = str(data.get("fecha_inicio", ""))[:10] if is_edit else today.isoformat()
        fin_val = str(data.get("fecha_fin", ""))[:10] if is_edit else (today + datetime.timedelta(days=30)).isoformat()

        self.dlg_p_ini = ft.TextField(
            label="Fecha Inicio",
            hint_text="Seleccione con el calendario",
            value=ini_val,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.dlg_pini_picker),
        )
        self.dlg_p_fin = ft.TextField(
            label="Fecha Fin",
            hint_text="Seleccione con el calendario",
            value=fin_val,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.dlg_pfin_picker),
        )
        
        self.dlg_p_error = ft.Text("", color=ERROR, size=13)
        self.dlg_p_save_btn = PrimaryButton(
            "Guardar",
            on_click=lambda e: self.page.run_task(self._save_promocion, e, data.get("id_promocion") if is_edit else None)
        )

        self.promo_dialog = ft.AlertDialog(
            title=ft.Text("Editar Promoción" if is_edit else "Nueva Promoción"),
            content=ft.Column(
                [
                    self.dlg_p_nombre,
                    ft.Row([self.dlg_p_pct, self.dlg_p_costo]),
                    ft.Row([self.dlg_p_ini, self.dlg_p_fin]),
                    self.dlg_p_error,
                ],
                spacing=12,
                width=450,
                height=300,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                GhostButton("Cancelar", on_click=lambda e: self.page.close(self.promo_dialog)),
                self.dlg_p_save_btn,
            ]
        )
        self.page.open(self.promo_dialog)

    async def _save_promocion(self, e, promo_id=None):
        self.dlg_p_save_btn.set_loading(True)
        self.dlg_p_error.value = ""
        self.page.update()

        nomb = (self.dlg_p_nombre.value or "").strip()
        pct_str = (self.dlg_p_pct.value or "").strip()
        costo_str = (self.dlg_p_costo.value or "").strip()
        ini_str = (self.dlg_p_ini.value or "").strip()
        fin_str = (self.dlg_p_fin.value or "").strip()

        if not nomb:
            self.dlg_p_error.value = "El nombre es obligatorio."
            self.dlg_p_save_btn.set_loading(False)
            self.page.update()
            return

        try:
            pct = float(pct_str)
            costo = int(costo_str)
            if pct <= 0 or pct > 100 or costo < 0:
                raise ValueError()
        except ValueError:
            self.dlg_p_error.value = "Valores numéricos de descuento (1-100) o costo inválidos."
            self.dlg_p_save_btn.set_loading(False)
            self.page.update()
            return

        try:
            # Validate ISO dates
            datetime.datetime.strptime(ini_str, "%Y-%m-%d")
            datetime.datetime.strptime(fin_str, "%Y-%m-%d")
        except ValueError:
            self.dlg_p_error.value = "Las fechas deben tener el formato AAAA-MM-DD."
            self.dlg_p_save_btn.set_loading(False)
            self.page.update()
            return

        payload = {
            "nombre": nomb,
            "porcentaje_descuento": pct,
            "costo_puntos": costo,
            "fecha_inicio": f"{ini_str}T00:00:00",
            "fecha_fin": f"{fin_str}T23:59:59",
        }

        try:
            if promo_id:
                await api_client.put(f"/promociones/{promo_id}", json=payload)
            else:
                await api_client.post("/promociones/", json=payload)
            self.page.close(self.promo_dialog)
            self._show_toast("Promoción guardada exitosamente.", SUCCESS)
            await self._load_promociones()
        except APIError as ex:
            self.dlg_p_error.value = ex.message
            self.dlg_p_save_btn.set_loading(False)
            self.page.update()
        except Exception:
            self.dlg_p_error.value = "Error al conectar con la API."
            self.dlg_p_save_btn.set_loading(False)
            self.page.update()

    async def _confirm_disable_promo(self, promo_id):
        async def run_disable(e=None):
            btn_ok.disabled = True
            self.page.update()
            try:
                await api_client.delete(f"/promociones/{promo_id}")
                self.page.close(confirm_dlg)
                self._show_toast("Promoción desactivada correctamente.", SUCCESS)
                await self._load_promociones()
            except Exception as ex:
                self.page.close(confirm_dlg)
                self._show_toast(f"Error al desactivar: {str(ex)}", ERROR)

        btn_cancelar = GhostButton("Cancelar", on_click=lambda e: self.page.close(confirm_dlg))
        btn_ok = DestructiveButton("Desactivar", on_click=run_disable)
        
        confirm_dlg = ft.AlertDialog(
            title=ft.Text("Desactivar Promoción"),
            content=ft.Text("¿Está seguro de que desea desactivar esta promoción? Los clientes ya no podrán canjearla."),
            actions=[btn_cancelar, btn_ok]
        )
        self.page.open(confirm_dlg)

    # --- CONFIGURACIÓN RECOMPENSAS ---
    def _build_config_tab(self):
        self.cfg_tasa = FormField(
            "Tasa de Conversión (tasa_conversion)",
            hint="Ej: 0.05 significa que el 5% de la compra se convierte en puntos",
            keyboard_type=ft.KeyboardType.NUMBER,
            width=360,
        )
        self.cfg_limite = IntField(
            "Límite Máximo de Puntos en Billetera",
            width=360, min_val=0,
        )
        self.cfg_expira = IntField(
            "Días de Expiración de Puntos",
            width=360, min_val=0,
        )
        self.cfg_error = ft.Text("", color=ERROR, size=13)
        self.cfg_save_btn = PrimaryButton(
            "Actualizar Configuración",
            icon=ft.Icons.SAVE,
            on_click=lambda e: self.page.run_task(self._save_config, e),
        )
        self.cfg_save_btn.width = 360

        self.config_container = ft.Container(
            content=ft.ProgressRing(color=PRIMARY),
            alignment=ft.alignment.center,
            expand=True,
        )
        return self.config_container

    async def _load_config(self):
        self.config_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        try:
            self.config_data = await api_client.get("/config/recompensas")
            self.cfg_tasa.value = str(self.config_data.get("tasa_conversion", 0.05))
            self.cfg_limite.value = str(self.config_data.get("limite_puntos_billetera", 10000))
            self.cfg_expira.value = str(self.config_data.get("dias_expiracion", 365))

            self.config_container.content = ft.Column(
                [
                    ft.Text("Parámetros del Sistema de Puntos", size=22,
                            weight=ft.FontWeight.W_600, color=PRIMARY_DARK, font_family="Fraunces"),
                    ft.Text("Configure las tasas de ganancia y límites del programa de recompensas.",
                            size=13, color=TEXT_SECONDARY),
                    ft.Container(height=10),
                    self.cfg_tasa,
                    self.cfg_limite,
                    self.cfg_expira,
                    self.cfg_error,
                    ft.Container(height=5),
                    self.cfg_save_btn,
                ],
                spacing=12,
            )
        except Exception as ex:
            self.config_container.content = ft.Text(f"Error al cargar la configuración: {str(ex)}", color=ERROR)
        self.page.update()

    async def _save_config(self, e):
        self.cfg_save_btn.set_loading(True)
        self.cfg_error.value = ""
        self.page.update()

        tasa_str = (self.cfg_tasa.value or "").strip()
        lim_str = (self.cfg_limite.value or "").strip()
        exp_str = (self.cfg_expira.value or "").strip()

        try:
            tasa = float(tasa_str)
            lim = int(lim_str)
            exp = int(exp_str)
            if tasa < 0 or tasa > 1 or lim < 0 or exp < 0:
                raise ValueError()
        except ValueError:
            self.cfg_error.value = "Valores ingresados inválidos."
            self.cfg_save_btn.set_loading(False)
            self.page.update()
            return

        payload = {
            "tasa_conversion": tasa,
            "limite_puntos_billetera": lim,
            "dias_expiracion": exp,
        }

        try:
            await api_client.put("/config/recompensas", json=payload)
            self._show_toast("Configuración del sistema de puntos actualizada.", SUCCESS)
            await self._load_config()
        except Exception as ex:
            self.cfg_error.value = f"Error al guardar: {str(ex)}"
            self.cfg_save_btn.set_loading(False)
            self.page.update()

    # --- CONSULTA PUNTOS TAB ---
    def _build_consulta_tab(self):
        self.cons_search = FormField(
            "Buscar Cliente",
            hint="Escriba documento o nombre...",
            width=250,
            on_submit=self._on_search_clients_click,
        )
        self.cons_search_btn = ft.IconButton(
            ft.Icons.SEARCH,
            icon_color=PRIMARY,
            on_click=self._on_search_clients_click,
        )

        self.cons_client_info = ft.Text("Debe ingresar el DNI de un cliente en el buscador para consultar su puntaje.", weight=ft.FontWeight.W_600, color=TEXT_PRIMARY)
        # SweetCoin balance badge — GOLD prominence for the points home.
        self.cons_balance_badge = ft.Container(visible=False)
        self.cons_table_container = ft.Container(
            content=ft.Text("Ingrese el DNI de un cliente en la barra de búsqueda superior para visualizar su información y movimientos de puntos.", color=TEXT_SECONDARY),
            alignment=ft.alignment.center,
            expand=True,
        )

        self.clients_dropdown = ft.Dropdown(
            label="Resultados de búsqueda",
            width=280,
            border_color=PRIMARY,
            on_change=self._on_client_dropdown_selected,
        )

        return ft.Column(
            [
                ft.Container(height=10),
                ft.Row([self.cons_search, self.cons_search_btn, self.clients_dropdown], spacing=10),
                ft.Divider(height=15),
                self.cons_client_info,
                self.cons_balance_badge,
                ft.Container(height=5),
                ft.Container(
                    content=self.cons_table_container,
                    expand=True,
                    bgcolor=BONE,
                    border_radius=RADIUS_MD,
                    padding=10,
                    shadow=ELEVATION_1,
                )
            ],
            expand=True,
        )

    async def _load_clients_list(self):
        # Initial empty or simple search
        pass

    async def _on_search_clients_click(self, e):
        query = (self.cons_search.value or "").strip()
        if not query:
            return
            
        try:
            res = await api_client.get("/clientes/", params={"q": query, "limite": 15})
            items = res.get("items", [])
            
            opts = []
            for c in items:
                nombre = f"{c['nombres']} {c.get('apellido_paterno') or ''}".strip()
                opts.append(ft.dropdown.Option(str(c["id_cliente"]), f"{nombre} ({c['numero_documento']})"))
                
            self.clients_dropdown.options = opts
            if opts:
                self.clients_dropdown.value = opts[0].key
                await self._load_selected_client_history(int(opts[0].key))
            else:
                self.clients_dropdown.value = None
                self.cons_client_info.value = "No se encontraron clientes."
                self.cons_balance_badge.visible = False
                self.cons_table_container.content = ft.Text("Sin movimientos.", color=TEXT_SECONDARY)
            self.page.update()
        except Exception as ex:
            self._show_toast(f"Error al buscar clientes: {str(ex)}", ERROR)

    async def _on_client_dropdown_selected(self, e):
        val = self.clients_dropdown.value
        if val:
            await self._load_selected_client_history(int(val))

    async def _load_selected_client_history(self, client_id):
        self.cons_table_container.content = ft.ProgressRing(color=PRIMARY)
        self.page.update()

        try:
            res = await api_client.get(f"/puntos/cliente/{client_id}")
            self.selected_client_points = res

            c_name = res.get("cliente") or "Cliente"
            c_points = res.get("puntos_actuales", 0)
            # Client name in info; balance shown via the GOLD SweetCoinBadge.
            self.cons_client_info.value = f"Cliente: {c_name}"
            self.cons_balance_badge.content = SweetCoinBadge(points=c_points, label="Balance SweetCoin")
            self.cons_balance_badge.visible = True

            movements = res.get("movimientos", [])
            if not movements:
                self.cons_table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.HISTORY_TOGGLE_OFF, size=32, color=TEXT_SECONDARY),
                        ft.Text("El cliente no registra movimientos de puntos.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for m in movements:
                    mtype = m.get("tipo_movimiento") or "ACUMULACION"
                    mtype_color = SUCCESS if mtype == "ACUMULACION" else ERROR
                    cant = m.get("cantidad", 0)
                    fecha = m.get("fecha_movimiento", "")[:16].replace("T", " ")
                    f_exp = m.get("fecha_expiracion", "")[:10] if m.get("fecha_expiracion") else "-"
                    v_id = f"#{m['id_venta']}" if m.get("id_venta") else "-"

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(mtype, color=mtype_color, weight=ft.FontWeight.BOLD)),
                                ft.DataCell(ft.Text(f"{cant}", color=mtype_color, weight=ft.FontWeight.BOLD)),
                                # Saldo resultante — SweetCoin balance indicator, GOLD/Fraunces.
                                ft.DataCell(ft.Text(str(m.get("saldo_puntos_resultante", 0)),
                                                    color=GOLD, weight=ft.FontWeight.W_600,
                                                    font_family="Fraunces")),
                                ft.DataCell(ft.Text(v_id)),
                                ft.DataCell(ft.Text(fecha)),
                                ft.DataCell(ft.Text(f_exp)),
                            ]
                        )
                    )

                self.cons_table_container.content = ft.ListView(
                    [
                        ft.Row(
                            [
                                ft.DataTable(
                                    expand=True,
                                    columns=[
                                        ft.DataColumn(ft.Text("Operación")),
                                        ft.DataColumn(ft.Text("Puntos")),
                                        ft.DataColumn(ft.Text("Saldo resultante")),
                                        ft.DataColumn(ft.Text("Venta")),
                                        ft.DataColumn(ft.Text("Fecha/Hora")),
                                        ft.DataColumn(ft.Text("Vencimiento")),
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
                self.cons_table_container.alignment = ft.alignment.top_center

        except Exception as ex:
            self.cons_table_container.content = ft.Text(f"Error al cargar movimientos: {str(ex)}", color=ERROR)
        self.page.update()

    # --- TOAST HELPER ---
    def _show_toast(self, text, color):
        from app.widgets.notify import notify_by_color
        notify_by_color(self.page, text, color)

    def _on_pini_change(self, e):
        if e.control.value:
            self.dlg_p_ini.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()

    def _on_pfin_change(self, e):
        if e.control.value:
            self.dlg_p_fin.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()
