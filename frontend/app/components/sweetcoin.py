"""SweetCoin loyalty badge. ONLY place GOLD is used."""
import flet as ft
from app.design_system import GOLD, INK


class SweetCoinBadge(ft.Container):
    """Points balance / reward indicator. Gold accent reserved for SweetCoin."""
    def __init__(self, *, points, label="SweetCoins"):
        super().__init__(
            content=ft.Row([
                ft.Icon(ft.Icons.EMOJI_EVENTS, color=GOLD, size=18),
                ft.Column([
                    ft.Text(label, size=10, color=INK, opacity=0.7),
                    ft.Text(f"{points:,.0f}", size=16, weight=ft.FontWeight.W_700, color=GOLD,
                            font_family="Fraunces"),
                ], spacing=0),
            ], spacing=6),
            padding=ft.padding.symmetric(horizontal=10, vertical=6),
            border_radius=12,
            bgcolor="rgba(212,162,76,0.10)",
            border=ft.border.all(1, "rgba(212,162,76,0.35)"),
        )
