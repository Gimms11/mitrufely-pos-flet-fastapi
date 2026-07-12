"""Cart line item + cart summary block."""
import flet as ft
from app.design_system import (BURGUNDY, ORANGE, INK, INK_500, OUTLINE_VARIANT, SP_2)


class CartLine(ft.Row):
    """One cart row: name, qty stepper, line total, remove."""
    def __init__(self, *, name, qty, line_total, on_inc=None, on_dec=None, on_remove=None):
        stepper = ft.Row([
            ft.IconButton(ft.Icons.REMOVE, on_click=on_dec, icon_size=16, width=28, height=28),
            ft.Text(str(qty), size=13, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER, width=28),
            ft.IconButton(ft.Icons.ADD, on_click=on_inc, icon_size=16, width=28, height=28),
        ], spacing=0)
        super().__init__([
            ft.Column([ft.Text(name, size=12, weight=ft.FontWeight.W_500, color=INK, max_lines=2,
                               overflow=ft.TextOverflow.ELLIPSIS)], expand=True, spacing=2),
            stepper,
            ft.Text(f"S/. {line_total:,.2f}", size=13, weight=ft.FontWeight.W_600, color=INK),
            ft.IconButton(ft.Icons.DELETE_OUTLINE, on_click=on_remove, icon_size=16, icon_color=BURGUNDY),
        ], spacing=SP_2, alignment=ft.MainAxisAlignment.SPACE_BETWEEN)


class CartSummary(ft.Column):
    """Subtotal / IGV / TOTAL block."""
    def __init__(self, *, subtotal, igv, total):
        super().__init__([
            _row("Subtotal", f"S/. {subtotal:,.2f}"),
            _row("IGV (18%)", f"S/. {igv:,.2f}"),
            ft.Divider(height=1, color=OUTLINE_VARIANT),
            ft.Row([ft.Text("TOTAL", size=13, weight=ft.FontWeight.W_600, color=INK_500),
                    ft.Container(expand=True),
                    ft.Text(f"S/. {total:,.2f}", font_family="Fraunces", size=24,
                            weight=ft.FontWeight.W_700, color=ORANGE)]),
        ], spacing=SP_2)


def _row(label, value):
    return ft.Row([ft.Text(label, size=13, color=INK_500),
                   ft.Container(expand=True),
                   ft.Text(value, size=14, weight=ft.FontWeight.W_500, color=INK)])
