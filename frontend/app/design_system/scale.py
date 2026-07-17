"""Spacing, radius, elevation, and motion tokens.

Replaces the scattered literals (border_radius=12, padding=20, BoxShadow(...))
duplicated across views. All views should import from here.
"""
import flet as ft

# --- Spacing (4-unit grid) ---
SP_1 = 4
SP_2 = 8
SP_3 = 12
SP_4 = 16
SP_5 = 20
SP_6 = 24
SP_8 = 32
SP_10 = 40
SP_14 = 56

# --- Radius ---
RADIUS_SM = 8
RADIUS_MD = 12
RADIUS_LG = 16
RADIUS_XL = 24
RADIUS_PILL = 999

# --- Page-level paddings ---
PAGE_PADDING = SP_8          # 32 — main content area
CARD_PADDING = SP_5          # 20 — inside cards
SECTION_PADDING = SP_8       # 32 — between major sections
SECTION_GAP = SP_6           # 24 — between cards in a row

# --- Elevation presets (replaces copy-pasted BoxShadow blocks) ---
from app.design_system.colors import INK

def _shadow(opacity: float, blur: float, spread: float = 0) -> list:
    return [ft.BoxShadow(spread_radius=spread, blur_radius=blur,
                         color=ft.Colors.with_opacity(opacity, INK))]

ELEVATION_0: list = []
ELEVATION_1 = _shadow(0.05, 10, 1)   # default card
ELEVATION_2 = _shadow(0.08, 16, 1)   # raised card / dialog
ELEVATION_3 = _shadow(0.12, 24, 2)   # topbar shadow on scroll, menu

# --- Motion ---
MOTION_FAST = 150
MOTION_NORMAL = 250
MOTION_SLOW = 400
EASE_OUT = ft.AnimationCurve.EASE_OUT_CUBIC
EASE_IN_OUT = ft.AnimationCurve.EASE_IN_OUT_CUBIC

def anim(duration: int = MOTION_NORMAL, curve=EASE_OUT) -> ft.Animation:
    return ft.Animation(duration=duration, curve=curve)
