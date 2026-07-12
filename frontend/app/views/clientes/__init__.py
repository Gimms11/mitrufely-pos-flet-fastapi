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

class ClientesView:
    def __init__(self, page: ft.Page):
        self.page = page
        self.clientes = []
        self.total_clientes = 0
        self.pagina_actual = 1
        self.limite = 10
        self.search_query = ""
        self.editing_id = None

    def build(self):
        # UI Components
        self.search_input = ft.TextField(
            label="Buscar por Documento o Nombre",
            hint_text="Escriba y presione Enter o Buscar",
            expand=True,
            on_submit=self._on_search_submit,
            border_color=PRIMARY,
            focused_border_color=PRIMARY_DARK,
        )
        self.search_btn = ft.IconButton(
            ft.Icons.SEARCH,
            icon_color=PRIMARY,
            on_click=self._on_search_submit,
            tooltip="Buscar",
        )
        self.clear_btn = ft.IconButton(
            ft.Icons.CLEAR,
            icon_color=ERROR,
            on_click=self._on_search_clear,
            tooltip="Limpiar búsqueda",
        )
        self.new_btn = ft.ElevatedButton(
            "Nuevo Cliente",
            icon=ft.Icons.ADD,
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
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
                                    "Gestión de Clientes",
                                    size=24,
                                    weight=ft.FontWeight.BOLD,
                                    color=TEXT_PRIMARY,
                                ),
                                ft.Text(
                                    "Administre clientes y consulte DNI/RUC con json.pe.",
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
                ft.Row(
                    [
                        self.search_input,
                        self.search_btn,
                        self.clear_btn,
                    ],
                    alignment=ft.MainAxisAlignment.START,
                ),
                ft.Container(height=10),
                ft.Container(
                    content=self.table_container,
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
                pagination_row,
            ],
            expand=True,
            spacing=0,
        )

        # Trigger initial load
        self.page.run_task(self._load_clientes)

        return self.view_column

    def _set_loading_state(self, loading: bool):
        self.search_input.disabled = loading
        self.search_btn.disabled = loading
        self.clear_btn.disabled = loading
        self.new_btn.disabled = loading
        self.prev_btn.disabled = loading or self.pagina_actual <= 1
        total_paginas = max(1, (self.total_clientes + self.limite - 1) // self.limite)
        self.next_btn.disabled = loading or self.pagina_actual >= total_paginas
        self.page.update()

    async def _load_clientes(self):
        self._set_loading_state(True)
        self.table_container.content = ft.ProgressRing(color=PRIMARY)
        self.table_container.alignment = ft.alignment.center
        self.page.update()

        try:
            # Query backend API
            params = {
                "pagina": self.pagina_actual,
                "limite": self.limite,
            }
            if self.search_query:
                params["q"] = self.search_query

            res = await api_client.get("/clientes/", params=params)
            self.clientes = res.get("items", [])
            self.total_clientes = res.get("total", 0)

            # Build Table
            if not self.clientes:
                self.table_container.content = ft.Column(
                    [
                        ft.Icon(ft.Icons.PEOPLE_OUTLINE, size=48, color=TEXT_SECONDARY),
                        ft.Text("No se encontraron clientes.", color=TEXT_SECONDARY),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                )
            else:
                rows = []
                for c in self.clientes:
                    nombre_completo = f"{c['nombres']} {c['apellido_paterno']} {c['apellido_materno']}".strip()
                    
                    def make_edit_handler(client_data):
                        return lambda e: self.page.run_task(self._open_edit_modal, client_data)

                    def make_delete_handler(client_data):
                        return lambda e: self.page.run_task(self._confirm_delete_client, client_data)

                    rows.append(
                        ft.DataRow(
                            cells=[
                                ft.DataCell(ft.Text(c.get("tipo_documento", "DNI"))),
                                ft.DataCell(ft.Text(c.get("numero_documento", ""))),
                                ft.DataCell(ft.Text(nombre_completo)),
                                ft.DataCell(ft.Text(c.get("telefono") or "-")),
                                ft.DataCell(ft.Text(c.get("email") or "-")),
                                ft.DataCell(ft.Text(str(c.get("puntos_actuales", 0)))),
                                ft.DataCell(
                                    ft.Row(
                                        [
                                            ft.IconButton(
                                                ft.Icons.EDIT,
                                                icon_color=PRIMARY,
                                                on_click=make_edit_handler(c),
                                                tooltip="Editar Cliente",
                                            ),
                                            ft.IconButton(
                                                ft.Icons.DELETE,
                                                icon_color=ERROR,
                                                on_click=make_delete_handler(c),
                                                tooltip="Eliminar Cliente",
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
                                        ft.DataColumn(ft.Text("Tipo Doc")),
                                        ft.DataColumn(ft.Text("Documento")),
                                        ft.DataColumn(ft.Text("Nombres / Razón Social")),
                                        ft.DataColumn(ft.Text("Teléfono")),
                                        ft.DataColumn(ft.Text("Email")),
                                        ft.DataColumn(ft.Text("Puntos")),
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
            total_paginas = max(1, (self.total_clientes + self.limite - 1) // self.limite)
            self.page_indicator.value = f"Página {self.pagina_actual} de {total_paginas} (Total: {self.total_clientes})"

        except Exception as ex:
            self.table_container.content = ft.Column(
                [
                    ft.Icon(ft.Icons.ERROR_OUTLINE, size=48, color=ERROR),
                    ft.Text(f"Error al cargar clientes: {str(ex)}", color=ERROR),
                    ft.ElevatedButton("Reintentar", on_click=lambda e: self.page.run_task(self._load_clientes)),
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
        await self._load_clientes()

    async def _on_search_clear(self, e):
        self.search_input.value = ""
        self.search_query = ""
        self.pagina_actual = 1
        await self._load_clientes()

    async def _prev_page(self, e):
        if self.pagina_actual > 1:
            self.pagina_actual -= 1
            await self._load_clientes()

    async def _next_page(self, e):
        total_paginas = (self.total_clientes + self.limite - 1) // self.limite
        if self.pagina_actual < total_paginas:
            self.pagina_actual += 1
            await self._load_clientes()

    # Modal Form for Creation / Edit
    async def _open_create_modal(self, e):
        self.editing_id = None
        await self._show_client_dialog(None)

    async def _open_edit_modal(self, client_data):
        self.editing_id = client_data["id_cliente"]
        await self._show_client_dialog(client_data)

    async def _show_client_dialog(self, data):
        # Form Fields
        is_edit = data is not None

        self.dlg_tipo_doc = ft.Dropdown(
            label="Tipo Documento",
            value=data.get("tipo_documento", "DNI") if is_edit else "DNI",
            options=[
                ft.dropdown.Option("DNI"),
                ft.dropdown.Option("RUC"),
            ],
            width=120,
            disabled=is_edit, # No cambiar tipo de doc en edición
        )

        self.dlg_num_doc = ft.TextField(
            label="Número Documento",
            value=data.get("numero_documento", "") if is_edit else "",
            expand=True,
            disabled=is_edit, # No cambiar doc en edición
            border_color=PRIMARY,
        )

        self.consult_loading = ft.ProgressRing(width=20, height=20, visible=False, color=PRIMARY)
        self.consult_status_text = ft.Text("", size=12, color=TEXT_SECONDARY)

        async def run_consult(e=None):
            doc = (self.dlg_num_doc.value or "").strip()
            dtype = self.dlg_tipo_doc.value
            if not doc:
                self.consult_status_text.value = "Ingrese el documento primero"
                self.consult_status_text.color = ERROR
                self.page.update()
                return

            if dtype == "DNI" and (len(doc) != 8 or not doc.isdigit()):
                self.consult_status_text.value = "DNI debe tener exactamente 8 dígitos"
                self.consult_status_text.color = ERROR
                self.page.update()
                return

            if dtype == "RUC" and (len(doc) != 11 or not doc.isdigit()):
                self.consult_status_text.value = "RUC debe tener exactamente 11 dígitos"
                self.consult_status_text.color = ERROR
                self.page.update()
                return

            self.consult_loading.visible = True
            self.consult_status_text.value = "Consultando en json.pe..."
            self.consult_status_text.color = TEXT_SECONDARY
            self.page.update()

            try:
                if dtype == "DNI":
                    path = f"/clientes/consultar-dni/{doc}"
                else:
                    path = f"/clientes/consultar-ruc/{doc}"

                res = await api_client.get(path)
                fuente = res.get("fuente")

                if fuente == "no_encontrado":
                    self.consult_status_text.value = "Documento no encontrado. Ingrese datos manualmente."
                    self.consult_status_text.color = WARNING
                else:
                    self.consult_status_text.value = f"Encontrado en {fuente.upper()}!"
                    self.consult_status_text.color = SUCCESS
                    
                    if dtype == "DNI":
                        c_data = res.get("cliente") or {}
                        self.dlg_nombres.value = c_data.get("nombres") or ""
                        self.dlg_ap_pat.value = c_data.get("apellido_paterno") or ""
                        self.dlg_ap_mat.value = c_data.get("apellido_materno") or ""
                        self.dlg_dir.value = c_data.get("direccion") or ""
                        self.dlg_tel.value = c_data.get("telefono") or ""
                        if c_data.get("sexo"):
                            self.dlg_sexo.value = c_data.get("sexo")
                        if c_data.get("fecha_nacimiento"):
                            self.dlg_f_nac.value = c_data.get("fecha_nacimiento")
                    else:
                        emp = res.get("empresa") or {}
                        self.dlg_nombres.value = emp.get("razon_social") or ""
                        self.dlg_ap_pat.value = ""
                        self.dlg_ap_mat.value = ""
                        self.dlg_dir.value = emp.get("direccion") or ""

            except APIError as ex:
                self.consult_status_text.value = f"Error: {ex.message}"
                self.consult_status_text.color = ERROR
            except Exception as ex:
                self.consult_status_text.value = f"Error de conexión"
                self.consult_status_text.color = ERROR
            finally:
                self.consult_loading.visible = False
                self.page.update()

        self.consult_btn = ft.IconButton(
            ft.Icons.SEARCH,
            icon_color=PRIMARY,
            on_click=run_consult,
            tooltip="Consultar DNI/RUC (json.pe)",
            visible=not is_edit,
        )

        self.dlg_nombres = ft.TextField(
            label="Nombres / Razón Social",
            value=data.get("nombres", "") if is_edit else "",
            expand=True,
        )
        self.dlg_ap_pat = ft.TextField(
            label="Apellido Paterno",
            value=data.get("apellido_paterno", "") if is_edit else "",
            expand=True,
        )
        self.dlg_ap_mat = ft.TextField(
            label="Apellido Materno",
            value=data.get("apellido_materno", "") if is_edit else "",
            expand=True,
        )

        self.dlg_fnac_picker = ft.DatePicker(
            on_change=self._on_fnac_change,
            first_date=datetime.datetime(1900, 1, 1),
            last_date=datetime.datetime.now(),
            value=datetime.datetime(1990, 1, 1),
        )
        self.page.overlay.append(self.dlg_fnac_picker)

        self.dlg_f_nac = ft.TextField(
            label="Fecha Nacimiento",
            value=str(data.get("fecha_nacimiento", ""))[:10] if is_edit and data.get("fecha_nacimiento") else "",
            hint_text="Seleccione con el calendario",
            expand=True,
            read_only=True,
            suffix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=lambda e: self.page.open(self.dlg_fnac_picker),
        )

        self.dlg_sexo = ft.Dropdown(
            label="Sexo",
            value=data.get("sexo", None) if is_edit else None,
            options=[
                ft.dropdown.Option("M", "Masculino"),
                ft.dropdown.Option("F", "Femenino"),
            ],
            expand=True,
        )

        self.dlg_tel = ft.TextField(
            label="Teléfono",
            value=data.get("telefono", "") if is_edit else "",
            expand=True,
        )
        self.dlg_email = ft.TextField(
            label="Email",
            value=data.get("email", "") if is_edit else "",
            expand=True,
        )
        self.dlg_dir = ft.TextField(
            label="Dirección",
            value=data.get("direccion", "") if is_edit else "",
            expand=True,
        )
        self.dlg_ref = ft.TextField(
            label="Referencia",
            value=data.get("referencia", "") if is_edit else "",
            expand=True,
        )

        self.dlg_error_text = ft.Text("", color=ERROR, size=13)
        self.dlg_save_btn = ft.ElevatedButton(
            "Guardar",
            style=ft.ButtonStyle(bgcolor=PRIMARY, color=ft.Colors.WHITE),
            on_click=lambda e: self.page.run_task(self._save_client),
        )

        # Build Dialog Layout
        content = ft.Column(
            [
                ft.Row([self.dlg_tipo_doc, self.dlg_num_doc, self.consult_btn, self.consult_loading], spacing=10),
                self.consult_status_text,
                ft.Row([self.dlg_nombres]),
                ft.Row([self.dlg_ap_pat, self.dlg_ap_mat]),
                ft.Row([self.dlg_f_nac, self.dlg_sexo]),
                ft.Row([self.dlg_tel, self.dlg_email]),
                ft.Row([self.dlg_dir]),
                ft.Row([self.dlg_ref]),
                self.dlg_error_text,
            ],
            spacing=10,
            width=550,
            height=450,
            scroll=ft.ScrollMode.AUTO,
        )

        self.dlg_cancel_btn = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(self.dialog))
        self.dialog = ft.AlertDialog(
            title=ft.Text("Editar Cliente" if is_edit else "Nuevo Cliente"),
            content=content,
            actions=[
                self.dlg_cancel_btn,
                self.dlg_save_btn,
            ],
        )

        self.page.open(self.dialog)

    async def _save_client(self, e=None):
        from app.widgets.forms import (
            validate_required, validate_email, validate_date,
            validate_dni, validate_ruc, mark_field_error, clear_field, mark_field_ok,
        )

        # Limpiar errores visuales previos
        self.dlg_error_text.value = ""
        for f in (self.dlg_num_doc, self.dlg_nombres, self.dlg_ap_pat,
                  self.dlg_ap_mat, self.dlg_email, self.dlg_f_nac):
            clear_field(f, self.dlg_error_text)
        self.page.update()

        tipo_doc = self.dlg_tipo_doc.value
        nombres, err_nom = validate_required(self.dlg_nombres.value, "Nombres / Razon Social")
        if err_nom:
            mark_field_error(self.dlg_nombres, err_nom, self.dlg_error_text)
            return

        # Validar documento segun tipo
        if tipo_doc == "DNI":
            num_doc, err_doc = validate_dni(self.dlg_num_doc.value)
        else:
            num_doc, err_doc = validate_ruc(self.dlg_num_doc.value)
        if err_doc:
            mark_field_error(self.dlg_num_doc, err_doc, self.dlg_error_text)
            return

        # Para DNI: apellidos obligatorios. Para RUC no aplican.
        ap_pat = (self.dlg_ap_pat.value or "").strip()
        ap_mat = (self.dlg_ap_mat.value or "").strip()
        if tipo_doc == "DNI" and (not ap_pat or not ap_mat):
            if not ap_pat:
                mark_field_error(self.dlg_ap_pat, "Apellido paterno obligatorio para DNI.", self.dlg_error_text)
            else:
                mark_field_error(self.dlg_ap_mat, "Apellido materno obligatorio para DNI.", self.dlg_error_text)
            return

        # Email opcional pero validado si se ingresa
        email, err_email = validate_email(self.dlg_email.value)
        if err_email:
            mark_field_error(self.dlg_email, err_email, self.dlg_error_text)
            return

        # Fecha opcional pero validada si se ingresa
        f_nac, err_fecha = validate_date(self.dlg_f_nac.value, "La fecha de nacimiento")
        if err_fecha:
            mark_field_error(self.dlg_f_nac, err_fecha, self.dlg_error_text)
            return

        # Marcar campos OK
        mark_field_ok(self.dlg_num_doc)
        mark_field_ok(self.dlg_nombres)

        tel = (self.dlg_tel.value or "").strip() or None
        direccion = (self.dlg_dir.value or "").strip() or None
        ref = (self.dlg_ref.value or "").strip() or None
        sexo = self.dlg_sexo.value or None

        payload = {
            "tipo_documento": tipo_doc,
            "numero_documento": num_doc,
            "nombres": nombres,
            "apellido_paterno": ap_pat,
            "apellido_materno": ap_mat,
            "fecha_nacimiento": f_nac,
            "sexo": sexo,
            "direccion": direccion,
            "email": email,
            "telefono": tel,
            "referencia": ref,
        }

        self.dlg_save_btn.disabled = True
        self.dlg_cancel_btn.disabled = True
        self.page.update()

        try:
            if self.editing_id:
                # Update
                await api_client.put(f"/clientes/{self.editing_id}", json=payload)
            else:
                # Create
                await api_client.post("/clientes/", json=payload)

            self.page.close(self.dialog)
            await self._load_clientes()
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

    async def _confirm_delete_client(self, client_data):
        id_cliente = client_data["id_cliente"]
        nombre = f"{client_data.get('nombres', '')} {client_data.get('apellido_paterno', '')} {client_data.get('apellido_materno', '')}".strip()

        async def run_delete(e=None):
            btn_eliminar.disabled = True
            btn_cancelar.disabled = True
            self.page.update()
            try:
                await api_client.delete(f"/clientes/{id_cliente}")
                self.page.close(confirm_dlg)
                await self._load_clientes()
            except APIError as ex:
                self.page.close(confirm_dlg)
                self._show_toast(f"Error: {ex.message}", ERROR)
                await self._load_clientes()
            except Exception as ex:
                self.page.close(confirm_dlg)
                self._show_toast("Error de conexión", ERROR)
                await self._load_clientes()

        btn_cancelar = ft.TextButton("Cancelar", on_click=lambda e: self.page.close(confirm_dlg))
        btn_eliminar = ft.ElevatedButton("Eliminar", style=ft.ButtonStyle(bgcolor=ERROR, color=ft.Colors.WHITE), on_click=run_delete)

        confirm_dlg = ft.AlertDialog(
            title=ft.Text("Confirmar Eliminación"),
            content=ft.Text(f"¿Está seguro de que desea eliminar al cliente '{nombre}'? Se realizará un soft-delete en el sistema."),
            actions=[
                btn_cancelar,
                btn_eliminar,
            ],
        )

        self.page.open(confirm_dlg)

    def _show_toast(self, text, color):
        from app.widgets.notify import notify_by_color
        notify_by_color(self.page, text, color)

    def _on_fnac_change(self, e):
        if e.control.value:
            self.dlg_f_nac.value = e.control.value.strftime("%Y-%m-%d")
            self.page.update()


