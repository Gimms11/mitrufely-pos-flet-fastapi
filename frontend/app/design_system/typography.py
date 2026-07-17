"""Font registration, type scale, and Material 3 TextTheme.

Fraunces (display/headings, crafted serif) + Inter (body/UI). Registered via
page.fonts in main.py; Theme.font_family sets Inter app-wide, and heading
roles use Fraunces via font_family on TextStyle.
"""
import flet as ft
from app.design_system.colors import INK, INK_500

# --- Font family keys (must match page.fonts keys in main.py) ---
DISPLAY = "Fraunces"   # headings, brand, totals
BODY = "Inter"         # everything else
MONO = "Consolas"      # logs / code-ish

# Static-font registration map consumed by main.py.
# Each value is an assets path (served by assets_dir="assets").
FONT_FILES = {
    f"{DISPLAY}-SemiBold": "/fonts/Fraunces-SemiBold.ttf",
    f"{DISPLAY}-Bold": "/fonts/Fraunces-Bold.ttf",
    f"{BODY}-Regular": "/fonts/Inter-Regular.ttf",
    f"{BODY}-Medium": "/fonts/Inter-Medium.ttf",
    f"{BODY}-SemiBold": "/fonts/Inter-SemiBold.ttf",
    f"{BODY}-Bold": "/fonts/Inter-Bold.ttf",
}

# Maps a family key to its default weight file (for Theme.font_family).
# Flet resolves "Inter" -> the family; per-control weight via TextStyle.weight.
FONT_FAMILIES = {DISPLAY: DISPLAY, BODY: BODY}

# --- Type scale: (family, size, weight) tuples ---
# Roles map onto M3 TextTheme slots AND are usable directly via text_style().
def _ts(family, size, weight=ft.FontWeight.NORMAL, color=INK) -> ft.TextStyle:
    return ft.TextStyle(font_family=family, size=size, weight=weight, color=color)

# Named roles (used directly by components)
ROLE_DISPLAY = _ts(DISPLAY, 34, ft.FontWeight.W_700)
ROLE_H1 = _ts(DISPLAY, 24, ft.FontWeight.W_600)
ROLE_H2 = _ts(DISPLAY, 20, ft.FontWeight.W_600)
ROLE_H3 = _ts(BODY, 16, ft.FontWeight.W_600)
ROLE_SUBTITLE = _ts(BODY, 14, ft.FontWeight.W_500, color=INK_500)
ROLE_BODY = _ts(BODY, 14)
ROLE_BODY_SM = _ts(BODY, 12)
ROLE_LABEL = _ts(BODY, 13, ft.FontWeight.W_500)
ROLE_CAPTION = _ts(BODY, 11, color=INK_500)
ROLE_CODE = _ts(MONO, 12)
ROLE_MONEY = _ts(DISPLAY, 22, ft.FontWeight.W_600)  # totals / KPI values


def text_theme() -> ft.TextTheme:
    """Material 3 TextTheme wired to the brand type scale."""
    return ft.TextTheme(
        display_large=ROLE_DISPLAY,
        display_medium=_ts(DISPLAY, 28, ft.FontWeight.W_700),
        display_small=_ts(DISPLAY, 22, ft.FontWeight.W_700),
        headline_large=ROLE_H1,
        headline_medium=ROLE_H2,
        headline_small=_ts(DISPLAY, 18, ft.FontWeight.W_600),
        title_large=ROLE_H2,
        title_medium=ROLE_H3,
        title_small=_ts(BODY, 14, ft.FontWeight.W_600),
        body_large=ROLE_BODY,
        body_medium=_ts(BODY, 13),
        body_small=ROLE_BODY_SM,
        label_large=ROLE_LABEL,
        label_medium=_ts(BODY, 12, ft.FontWeight.W_500),
        label_small=ROLE_CAPTION,
    )
