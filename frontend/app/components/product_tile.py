"""Product catalog tile."""
import flet as ft
from app.design_system import (BONE, BURGUNDY, ORANGE, INK, INK_500, OUTLINE_VARIANT,
                                RADIUS_MD, SP_1, SP_2, SP_3, SP_4, anim, MOTION_NORMAL, BURGUNDY_TINT)
from app.ui.data import Badge


class ProductTile(ft.Container):
    """A selectable product card for the POS catalog grid with image support."""
    def __init__(self, *, name, price, stock_status="ok", category=None, imagen_url=None, on_click=None,
                 selected=False):
        self._selected = selected
        
        # Stock Badge
        stock_badge = {
            "ok": Badge("En stock", tone="success", icon=ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINED, size=12)),
            "low": Badge("Bajo", tone="warning", icon=ft.Icon(ft.Icons.WARNING_AMBER, size=12)),
            "out": Badge("Agotado", tone="error", icon=ft.Icon(ft.Icons.REMOVE_CIRCLE_OUTLINED, size=12)),
        }.get(stock_status, Badge(stock_status or "", tone="neutral"))
        
        # Image or Placeholder
        if imagen_url:
            image_control = ft.Container(
                content=ft.Image(
                    src=imagen_url,
                    fit=ft.ImageFit.COVER,
                    border_radius=8,
                ),
                height=80,
                border_radius=8,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            )
        else:
            image_control = ft.Container(
                content=ft.Icon(ft.Icons.BAKERY_DINING, size=32, color=BURGUNDY),
                bgcolor=BURGUNDY_TINT,
                height=80,
                border_radius=8,
                alignment=ft.alignment.center,
            )
            
        border = ft.border.all(2, ORANGE) if selected else ft.border.all(1, OUTLINE_VARIANT)
        super().__init__(
            on_click=on_click, border=border, bgcolor=BONE, border_radius=RADIUS_MD,
            padding=SP_3,
            content=ft.Column(
                [
                    image_control,
                    ft.Row(
                        [
                            ft.Text(name, size=13, weight=ft.FontWeight.W_600, color=INK,
                                    max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, expand=True),
                            stock_badge
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Row(
                        [
                            ft.Text(category or "", size=10, color=INK_500, expand=True),
                            ft.Text(f"S/. {price:,.2f}", size=15, weight=ft.FontWeight.W_700, color=ORANGE),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    )
                ],
                spacing=SP_2,
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )
