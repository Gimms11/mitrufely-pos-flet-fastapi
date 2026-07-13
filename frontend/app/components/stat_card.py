"""Unified KPI stat card."""
import flet as ft
from app.design_system import (BONE, BURGUNDY, ORANGE, INK, INK_500, OUTLINE_VARIANT,
                               SUCCESS, WARNING, ERROR, GOLD,
                               RADIUS_MD, SP_4, SP_5, ELEVATION_1)


# Map legacy color roles to "tone" for the icon chip
_TONE_COLORS = {"success": SUCCESS, "warning": WARNING, "error": ERROR,
                "brand": BURGUNDY, "accent": ORANGE, "gold": GOLD}


class StatCard(ft.Container):
    """Unified KPI card: label + value + subtext + icon chip. Replaces the 3 divergent
    _create_stat_card implementations (dashboard/caja/pos)."""
    def __init__(self, *, title, value, subtext="", icon=None, color=BURGUNDY,
                 on_click=None, on_hover_tint=True):
        self._on_click = on_click
        chip_color = color
        super().__init__(
            col={"xs": 12, "sm": 6, "lg": 3},
            bgcolor=BONE,
            padding=SP_5,
            border_radius=RADIUS_MD,
            shadow=ELEVATION_1,
            on_click=on_click,
            on_hover=self._hover if (on_click and on_hover_tint) else None,
            animate=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            content=ft.Row(
                [
                    ft.Column(
                        [
                            ft.Text(title, size=13, color=INK_500, weight=ft.FontWeight.W_500),
                            ft.Text(value, size=26, color=INK, weight=ft.FontWeight.W_700,
                                    font_family="Fraunces"),
                            ft.Text(subtext, size=11, color=chip_color),
                        ],
                        spacing=4, expand=True,
                    ),
                    ft.Container(
                        padding=SP_4,
                        bgcolor=ft.Colors.with_opacity(0.12, chip_color),
                        border_radius=RADIUS_MD,
                        content=ft.Icon(icon, color=chip_color, size=28),
                    ),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
        )

    def _hover(self, e):
        try:
            e.control.bgcolor = "#FCFBF9" if e.data == "true" else BONE
            e.control.update()
        except Exception:
            pass
