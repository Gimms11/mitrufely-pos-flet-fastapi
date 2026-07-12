"""Brand button variants built on ft.ElevatedButton/ft.OutlinedButton/ft.TextButton."""
import flet as ft
from app.design_system import (
    ORANGE, BURGUNDY, BURGUNDY_DARK, BONE, INK, ERROR, OUTLINE,
    RADIUS_MD, RADIUS_PILL,
)


def _state_color(base, hover=None):
    return {
        ft.ControlState.HOVERED: hover or base,
        ft.ControlState.DEFAULT: base,
    }


class PrimaryButton(ft.ElevatedButton):
    """Orange CTA. Use for the single most important action per screen."""
    def __init__(self, text, *, on_click=None, icon=None,
                 full_width=False, loading=False, size="md", disabled=False):
        h = {"sm": 36, "md": 44, "lg": 52}[size]
        super().__init__(
            text, on_click=on_click, icon=icon,
            disabled=disabled or loading,
            height=h,
            style=ft.ButtonStyle(
                bgcolor=_state_color(ORANGE, BURGUNDY),
                color=BONE,
                elevation={ft.ControlState.DEFAULT: 2, ft.ControlState.HOVERED: 4,
                           ft.ControlState.DISABLED: 0},
                padding=ft.padding.symmetric(horizontal=20, vertical=4),
                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD),
            ),
        )
        if full_width:
            self.expand = True
        if loading:
            self.icon = ft.ProgressBar(width=16, height=16, color=BONE)


class SecondaryButton(ft.OutlinedButton):
    """Burgundy-outlined supporting action."""
    def __init__(self, text, *, on_click=None, icon=None, full_width=False,
                 size="md", disabled=False):
        h = {"sm": 36, "md": 44, "lg": 52}[size]
        super().__init__(
            text, on_click=on_click, icon=icon, disabled=disabled, height=h,
            style=ft.ButtonStyle(
                color=BURGUNDY,
                side=ft.BorderSide(1, BURGUNDY),
                bgcolor=_state_color("transparent", "rgba(92,15,27,0.06)"),
                padding=ft.padding.symmetric(horizontal=18, vertical=4),
                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD),
            ),
        )
        if full_width:
            self.expand = True


class GhostButton(ft.TextButton):
    """Tertiary text-only action."""
    def __init__(self, text, *, on_click=None, icon=None, disabled=False):
        super().__init__(text, on_click=on_click, icon=icon, disabled=disabled,
                         style=ft.ButtonStyle(color=BURGUNDY,
                                              shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)))


class DestructiveButton(ft.ElevatedButton):
    """Error-red destructive action (delete, void sale)."""
    def __init__(self, text, *, on_click=None, icon=None, full_width=False, size="md",
                 disabled=False):
        h = {"sm": 36, "md": 44, "lg": 52}[size]
        super().__init__(
            text, on_click=on_click, icon=icon, disabled=disabled, height=h,
            style=ft.ButtonStyle(
                bgcolor=_state_color(ERROR, "#8E1D17"),
                color=BONE, elevation={ft.ControlState.DEFAULT: 2, ft.ControlState.HOVERED: 4},
                padding=ft.padding.symmetric(horizontal=18, vertical=4),
                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD),
            ),
        )
        if full_width:
            self.expand = True
