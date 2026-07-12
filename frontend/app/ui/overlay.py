"""Branded dialogs. Replace fixed-width AlertDialogs rebuilt per view."""
import flet as ft
from app.design_system import BONE, BURGUNDY, INK, OUTLINE_VARIANT, RADIUS_LG, SP_4, SP_6
from app.ui.buttons import PrimaryButton, SecondaryButton, DestructiveButton


def dialog(*, title, content, actions=None, width=None, height=None):
    """Returns an ft.AlertDialog. Caller does page.open(dialog(...))."""
    return ft.AlertDialog(
        modal=True, title=ft.Text(title, size=20, weight=ft.FontWeight.W_600,
                                  color=INK, font_family="Fraunces"),
        content=content,
        actions=actions or [],
        actions_alignment=ft.MainAxisAlignment.END,
        inset_padding=ft.padding.symmetric(horizontal=40, vertical=24),
    )


def confirm_dialog(*, page, title, message, confirm_text="Confirmar",
                   cancel_text="Cancelar", destructive=False, on_confirm=None):
    """Standard confirm. Opens itself on page. on_confirm(value=True) called on confirm."""
    def close(e):
        page.close(dlg)
    def confirm(e):
        page.close(dlg)
        if on_confirm: on_confirm(True)
    btn = DestructiveButton(confirm_text, on_click=confirm) if destructive \
        else PrimaryButton(confirm_text, on_click=confirm)
    dlg = dialog(
        title=title,
        content=ft.Text(message, size=14, color=INK),
        actions=[SecondaryButton(cancel_text, on_click=close), btn],
    )
    page.open(dlg)
    return dlg
