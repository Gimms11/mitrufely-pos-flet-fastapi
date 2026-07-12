"""Product catalog tile."""
import flet as ft
from app.design_system import (BONE, BURGUNDY, ORANGE, INK, INK_500, OUTLINE_VARIANT,
                               RADIUS_MD, SP_2, SP_4, anim, MOTION_NORMAL)
from app.ui.data import Badge


class ProductTile(ft.Container):
    """A selectable product card for the POS catalog grid."""
    def __init__(self, *, name, price, stock_status="ok", category=None, on_click=None,
                 selected=False):
        self._selected = selected
        stock_badge = {
            "ok": Badge("En stock", tone="success", icon=ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINED, size=12)),
            "low": Badge("Bajo", tone="warning", icon=ft.Icon(ft.Icons.WARNING_AMBER, size=12)),
            "out": Badge("Agotado", tone="error", icon=ft.Icon(ft.Icons.REMOVE_CIRCLE_OUTLINED, size=12)),
        }.get(stock_status, Badge(stock_status or "", tone="neutral"))
        border = ft.border.all(2, ORANGE) if selected else ft.border.all(1, OUTLINE_VARIANT)
        super().__init__(
            on_click=on_click, border=border, bgcolor=BONE, border_radius=RADIUS_MD,
            padding=SP_4, animate=anim(MOTION_NORMAL),
            ink=True,
            content=ft.Column(
                [
                    ft.Row([ft.Icon(ft.Icons.BAKERY_DINING, color=BURGUNDY),
                            ft.Container(expand=True), stock_badge]),
                    ft.Text(name, size=14, weight=ft.FontWeight.W_600, color=INK,
                            max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                    ft.Text(category or "", size=11, color=INK_500),
                    ft.Container(expand=True),
                    ft.Text(f"S/. {price:,.2f}", size=18, weight=ft.FontWeight.W_700, color=ORANGE,
                            font_family="Fraunces"),
                ],
                spacing=SP_2, expand=True,
            ),
        )
