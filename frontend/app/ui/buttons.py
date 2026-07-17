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
        self._original_text = text
        self._original_icon = icon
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
            self.set_loading(True)

    def set_loading(self, loading: bool):
        self.disabled = loading
        if loading:
            self.text = ""
            self.icon = None
            self.content = ft.Row(
                [
                    ft.ProgressRing(width=16, height=16, stroke_width=2, color=BONE),
                    ft.Text(self._original_text, color=BONE, weight=ft.FontWeight.W_500)
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
                tight=True,
            )
        else:
            self.text = self._original_text
            self.icon = self._original_icon
            self.content = None
        try:
            self.update()
        except Exception:
            pass


class SecondaryButton(ft.OutlinedButton):
    """Burgundy-outlined supporting action."""
    def __init__(self, text, *, on_click=None, icon=None, full_width=False,
                 loading=False, size="md", disabled=False):
        h = {"sm": 36, "md": 44, "lg": 52}[size]
        self._original_text = text
        self._original_icon = icon
        super().__init__(
            text, on_click=on_click, icon=icon, disabled=disabled or loading, height=h,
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
        if loading:
            self.set_loading(True)

    def set_loading(self, loading: bool):
        self.disabled = loading
        if loading:
            self.text = ""
            self.icon = None
            self.content = ft.Row(
                [
                    ft.ProgressRing(width=16, height=16, stroke_width=2, color=BURGUNDY),
                    ft.Text(self._original_text, color=BURGUNDY, weight=ft.FontWeight.W_500)
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
                tight=True,
            )
        else:
            self.text = self._original_text
            self.icon = self._original_icon
            self.content = None
        try:
            self.update()
        except Exception:
            pass


class GhostButton(ft.TextButton):
    """Tertiary text-only action."""
    def __init__(self, text, *, on_click=None, icon=None, disabled=False):
        super().__init__(text, on_click=on_click, icon=icon, disabled=disabled,
                         style=ft.ButtonStyle(color=BURGUNDY,
                                              shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)))


class DestructiveButton(ft.ElevatedButton):
    """Error-red destructive action (delete, void sale)."""
    def __init__(self, text, *, on_click=None, icon=None, full_width=False,
                 loading=False, size="md", disabled=False):
        h = {"sm": 36, "md": 44, "lg": 52}[size]
        self._original_text = text
        self._original_icon = icon
        super().__init__(
            text, on_click=on_click, icon=icon, disabled=disabled or loading, height=h,
            style=ft.ButtonStyle(
                bgcolor=_state_color(ERROR, "#8E1D17"),
                color=BONE, elevation={ft.ControlState.DEFAULT: 2, ft.ControlState.HOVERED: 4},
                padding=ft.padding.symmetric(horizontal=18, vertical=4),
                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD),
            ),
        )
        if full_width:
            self.expand = True
        if loading:
            self.set_loading(True)

    def set_loading(self, loading: bool):
        self.disabled = loading
        if loading:
            self.text = ""
            self.icon = None
            self.content = ft.Row(
                [
                    ft.ProgressRing(width=16, height=16, stroke_width=2, color=BONE),
                    ft.Text(self._original_text, color=BONE, weight=ft.FontWeight.W_500)
                ],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=8,
                tight=True,
            )
        else:
            self.text = self._original_text
            self.icon = self._original_icon
            self.content = None
        try:
            self.update()
        except Exception:
            pass
