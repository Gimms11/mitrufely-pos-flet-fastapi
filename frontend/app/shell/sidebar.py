"""Collapsible burgundy sidebar with grouped nav and state-based highlight."""
import flet as ft
from app.design_system import (BURGUNDY, ORANGE, BONE, SP_2, SP_3, SP_4,
                               anim, MOTION_NORMAL)
from app.shell.sections import sections_for_role, SECTION_GROUPS
from app.stores.app_state import app_state


class Sidebar(ft.Container):
    def __init__(self, *, page, on_navigate, on_logout, collapsed=False):
        self._page = page
        self._on_navigate = on_navigate
        self._on_logout = on_logout
        self._collapsed = collapsed
        super().__init__(bgcolor=BURGUNDY, animate=anim(MOTION_NORMAL))
        self._render()

    def toggle_collapse(self):
        self._collapsed = not self._collapsed
        self._render()
        try:
            self._page.update()
        except Exception:
            pass

    def _render(self):
        self.width = 72 if self._collapsed else 264
        role = (app_state.user_role or "cajero").lower()
        secs = sections_for_role(role)
        grouped = {g: [] for g in SECTION_GROUPS}
        for (k, l, i, g) in secs:
            grouped.setdefault(g, []).append((k, l, i))

        nav_children = []
        for g in SECTION_GROUPS:
            if not grouped.get(g):
                continue
            if not self._collapsed:
                nav_children.append(ft.Text(g.upper(), size=10, color=BONE,
                                            weight=ft.FontWeight.W_600, opacity=0.6))
            for (k, l, i) in grouped[g]:
                nav_children.append(self._nav_item(k, l, i))

        # Brand block
        if self._collapsed:
            brand = ft.Container(
                content=ft.IconButton(ft.Icons.MENU, on_click=lambda e: self.toggle_collapse(),
                                      icon_color=BONE, icon_size=20, tooltip="Expandir menú"),
                alignment=ft.alignment.center, padding=SP_2,
            )
        else:
            brand = ft.Column([
                ft.Row([
                    ft.Text("Mitrufely", font_family="Fraunces", size=20, weight=ft.FontWeight.W_700, color=BONE),
                    ft.Container(expand=True),
                    ft.IconButton(ft.Icons.MENU_OPEN, on_click=lambda e: self.toggle_collapse(),
                                  icon_color=BONE, icon_size=18, tooltip="Colapsar"),
                ], spacing=0),
                ft.Text(f"{app_state.user_name or ''} · {(app_state.user_role or '').upper()}",
                        size=11, color=BONE, opacity=0.7),
            ], spacing=2)

        # User/logout footer
        logout = ft.Container(
            on_click=lambda e: self._on_logout(),
            ink=True, border_radius=8,
            padding=ft.padding.symmetric(horizontal=16, vertical=10),
            content=ft.Row([
                ft.Icon(ft.Icons.LOGOUT, color=BONE, size=18, opacity=0.8),
                ft.Text("Cerrar sesión", color=BONE, size=13, opacity=0.8) if not self._collapsed else ft.Container(),
            ], spacing=10),
        )

        self.content = ft.Container(
            padding=ft.padding.only(top=SP_4, left=SP_3, right=SP_3, bottom=SP_3),
            content=ft.Column([
                brand,
                ft.Divider(height=1, color="rgba(255,255,255,0.15)"),
                ft.Container(height=SP_2),
                ft.Column(nav_children, spacing=2, scroll=ft.ScrollMode.AUTO, expand=True),
                ft.Divider(height=1, color="rgba(255,255,255,0.15)"),
                ft.Container(height=SP_2),
                logout,
            ], spacing=0),
        )

    def _nav_item(self, key, label, icon):
        selected = app_state.current_section == key
        bg = "rgba(255,122,69,0.18)" if selected else "transparent"
        fg = BONE
        # left accent strip for active
        strip = ft.Container(width=3, height=24, bgcolor=ORANGE, border_radius=2) if selected \
            else ft.Container(width=3)
        content = ft.Row([
            strip,
            ft.Icon(icon, color=fg, size=20),
            ft.Text(label, color=fg, size=13, weight=ft.FontWeight.W_600 if selected else ft.FontWeight.NORMAL,
                    visible=not self._collapsed),
        ], spacing=10)
        return ft.Container(
            content=content, bgcolor=bg, ink=True, border_radius=8,
            padding=ft.padding.symmetric(horizontal=8, vertical=10),
            on_click=lambda e, k=key: self._on_navigate(k),
            on_hover=self._hover,
        )

    def _hover(self, e):
        try:
            if e.data == "true":
                e.control.bgcolor = "rgba(255,255,255,0.08)"
            else:
                e.control.bgcolor = "transparent"
            e.control.update()
        except Exception:
            pass

    def refresh_highlight(self):
        """Called by AppShell after current_section changes — re-render without full rebuild."""
        self._render()
