"""Data-display primitives: Badge/Chip, PaginationBar, FilterBar, BrandDataTable."""
import flet as ft
from app.design_system import (
    BURGUNDY, ORANGE, SUCCESS, WARNING, ERROR, GOLD, BONE, INK, INK_500,
    BURGUNDY_TINT, ORANGE_TINT, OUTLINE, OUTLINE_VARIANT, RADIUS_PILL, RADIUS_MD,
    SP_2, SP_3, SP_4,
)

TONES = {
    "brand": (BURGUNDY, BONE),
    "accent": (ORANGE, BONE),
    "gold": (GOLD, INK),
    "success": (SUCCESS, BONE),
    "warning": (WARNING, BONE),
    "error": (ERROR, BONE),
    "neutral": (BURGUNDY_TINT, BURGUNDY),
}


class Badge(ft.Container):
    """Small pill status indicator. tone in TONES."""
    def __init__(self, text, *, tone="neutral", icon=None, size=11):
        bg, fg = TONES.get(tone, TONES["neutral"])
        content = ft.Row([icon, ft.Text(text, color=fg, size=size, weight=ft.FontWeight.W_600)]
                         if icon else [ft.Text(text, color=fg, size=size, weight=ft.FontWeight.W_600)],
                         spacing=4)
        super().__init__(content=content, bgcolor=bg, padding=ft.padding.symmetric(horizontal=8, vertical=3),
                         border_radius=RADIUS_PILL)


class Chip(ft.Container):
    """Larger selectable chip (e.g. category filter)."""
    def __init__(self, text, *, selected=False, on_click=None, icon=None):
        bg = ORANGE if selected else BURGUNDY_TINT
        fg = BONE if selected else BURGUNDY
        content = ft.Row([icon, ft.Text(text, color=fg, size=13, weight=ft.FontWeight.W_600)]
                         if icon else [ft.Text(text, color=fg, size=13, weight=ft.FontWeight.W_600)],
                         spacing=6)
        super().__init__(content=content, bgcolor=bg, on_click=on_click,
                         padding=ft.padding.symmetric(horizontal=14, vertical=8),
                         border_radius=RADIUS_MD,
                         border=ft.border.all(1, ORANGE if selected else OUTLINE))


class PaginationBar(ft.Row):
    """prev / 'page x de n' / next. Replaces the duplicated row in every list view."""
    def __init__(self, *, page, current=1, total_pages=1, on_prev=None, on_next=None, on_page=None):
        self._page_ref = page
        prev = ft.IconButton(ft.Icons.CHEVRON_LEFT, on_click=on_prev, disabled=current <= 1)
        nxt = ft.IconButton(ft.Icons.CHEVRON_RIGHT, on_click=on_next, disabled=current >= total_pages)
        info = ft.Text(f"Página {current} de {max(total_pages, 1)}", size=12, color=INK_500)
        super().__init__([prev, info, nxt], alignment=ft.MainAxisAlignment.CENTER, spacing=8)


class FilterBar(ft.Container):
    """Declarative filter row. fields=[(control, weight_col), ...]; on_apply callback."""
    def __init__(self, fields, *, on_apply=None, on_clear=None, label="Filtros"):
        self._on_apply = on_apply
        self._on_clear = on_clear
        controls = [f for f, _ in fields]
        actions = []
        if on_clear:
            actions.append(ft.TextButton("Limpiar", on_click=self._clear, icon=ft.Icons.FILTER_ALT_OFF))
        if on_apply:
            actions.append(ft.ElevatedButton("Aplicar", on_click=self._apply, icon=ft.Icons.FILTER_ALT,
                       style=ft.ButtonStyle(bgcolor=BURGUNDY, color=BONE,
                                            shape=ft.RoundedRectangleBorder(radius=RADIUS_MD))))
        inner = ft.Row(controls + [ft.Container(expand=True)] + actions, spacing=SP_3)
        super().__init__(content=inner, bgcolor=BONE, padding=SP_4,
                         border_radius=RADIUS_MD, border=ft.border.all(1, OUTLINE_VARIANT))

    def _apply(self, e):
        if self._on_apply: self._on_apply(e)
    def _clear(self, e):
        if self._on_clear: self._on_clear(e)


def brand_data_table(columns, rows):
    """Thin wrapper over ft.DataTable applying the brand data_table_theme by default.
    columns: list[str] (headers). rows: list[list[ft.Control|str]] (each cell)."""
    col_objs = [ft.DataColumn(ft.Text(c)) for c in columns]
    row_objs = []
    for r in rows:
        cells = [ft.DataCell(ft.Text(c) if isinstance(c, str) else c) for c in r]
        row_objs.append(ft.DataRow(cells=cells))
    return ft.DataTable(columns=col_objs, rows=row_objs, expand=True)
