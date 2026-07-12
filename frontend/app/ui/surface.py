"""Surface containers: SurfaceCard (elevated card) and Panel (bordered sub-section)."""
import flet as ft
from app.design_system import (
    BONE, CREAM, OUTLINE, OUTLINE_VARIANT, INK, ELEVATION_1, ELEVATION_0,
    RADIUS_MD, RADIUS_LG, CARD_PADDING, SP_4, SP_5, anim, MOTION_NORMAL,
    ROLE_H2, ROLE_BODY_SM,
)


class SurfaceCard(ft.Container):
    """Standard elevated content card. Replaces the 3 divergent stat cards
    and every inline `bgcolor=SURFACE, border_radius=12, shadow=BoxShadow(...)`."""

    def __init__(self, content, *, title=None, subtitle=None, icon=None,
                 actions=None, elevation=1, padding=CARD_PADDING, radius=RADIUS_MD,
                 bgcolor=BONE, animate=True, expand=None):
        body = content
        if title is not None or actions is not None:
            header = ft.Row(
                [
                    ft.Column(
                        [
                            ft.Row([icon, ft.Text(title, **_kw(ROLE_H2))] if icon else [ft.Text(title, **_kw(ROLE_H2))],
                                   spacing=8) if title else ft.Container(),
                            ft.Text(subtitle, **_kw(ROLE_BODY_SM)) if subtitle else ft.Container(),
                        ],
                        spacing=2, expand=True,
                    ),
                    *(actions or []),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            )
            body = ft.Column([header, ft.Divider(height=1, color=OUTLINE_VARIANT), content],
                             spacing=SP_4)
        super().__init__(
            content=body, bgcolor=bgcolor,
            border_radius=radius, padding=padding,
            shadow=(ELEVATION_1 if elevation >= 1 else ELEVATION_0) if elevation else None,
            animate=anim(MOTION_NORMAL) if animate else None,
            expand=expand,
        )


class Panel(ft.Container):
    """Bordered, non-elevated sub-section panel (e.g. cart summary inside a card)."""

    def __init__(self, content, *, padding=SP_4, radius=RADIUS_MD, bgcolor=CREAM):
        super().__init__(content=content, bgcolor=bgcolor, padding=padding,
                         border_radius=radius,
                         border=ft.border.all(1, OUTLINE_VARIANT))


def _kw(style: ft.TextStyle) -> dict:
    """TextStyle -> kwargs for ft.Text (font_family/size/weight/color)."""
    return {"font_family": style.font_family, "size": style.size,
            "weight": style.weight, "color": style.color}
