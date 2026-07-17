"""Page-level layout primitives: PageHeader, SectionTitle, EmptyState."""
import flet as ft
from app.design_system import INK, INK_500, BURGUNDY, SP_4
from app.ui.buttons import PrimaryButton


class PageHeader(ft.Column):
    """Top of every section: title + subtitle + action rail (right)."""
    def __init__(self, title, *, subtitle=None, actions=None):
        title_row = ft.Row(
            [ft.Text(title, font_family="Fraunces", size=24, weight=ft.FontWeight.W_600, color=INK),
             ft.Container(expand=True),
             *(actions or [])],
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        )
        children = [title_row]
        if subtitle:
            children.append(ft.Text(subtitle, size=13, color=INK_500))
        super().__init__(controls=children, spacing=4)


class SectionTitle(ft.Text):
    def __init__(self, text):
        super().__init__(text, font_family="Inter", size=16, weight=ft.FontWeight.W_600, color=BURGUNDY)


class EmptyState(ft.Column):
    """Standard empty/placeholder block."""
    def __init__(self, *, title="Sin datos", message="", icon=ft.Icons.INBOX_OUTLINED,
                 action_text=None, on_action=None):
        children = [
            ft.Icon(icon, size=48, color=INK_500),
            ft.Text(title, size=16, weight=ft.FontWeight.W_600, color=INK),
            ft.Text(message, size=13, color=INK_500, text_align=ft.TextAlign.CENTER),
        ]
        if action_text:
            children.append(PrimaryButton(action_text, on_click=on_action, icon=ft.Icons.ADD))
        super().__init__(controls=children, alignment=ft.MainAxisAlignment.CENTER,
                         horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=SP_4)
