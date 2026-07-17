"""Mitrufely brand color tokens and Material 3 ColorScheme mapping.

Brand spec colors map onto ft.ColorScheme so native Flet controls inherit
the brand automatically. Derived container/outline shades are tuned for
WCAG-AA contrast on the BONE surface (#FCFBF9).
"""
import flet as ft

# --- Brand spec colors (do not change) ---
BURGUNDY = "#5C0F1B"        # primary brand
BURGUNDY_DARK = "#4A0A14"   # secondary brand (hover/depth)
ORANGE = "#FF7A45"          # accent (CTA, active, totals)
CREAM = "#F7F6F5"           # background
BONE = "#FCFBF9"            # surface (cards, panels, dialogs)
INK = "#2A1115"             # primary text
GOLD = "#D4A24C"            # SweetCoin only (loyalty/rewards)

# --- Derived shades (contrast-tuned) ---
BURGUNDY_LIGHT = "#7A2230"           # primary_container-ish (hover tint on burgundy)
BURGUNDY_TINT = "#F3E6E8"            # secondary_container (subtle burgundy wash on bone)
ORANGE_TINT = "#FFDDC9"              # tertiary_container (subtle orange wash)
INK_700 = "#3D1F23"
INK_500 = "#6B4A4E"
INK_400 = "#9A8084"                  # secondary/tertiary text
OUTLINE = "#D9CFCB"                  # borders on bone
OUTLINE_VARIANT = "#ECE5E1"          # dividers
SUCCESS = "#2E7D4F"                  # brand-friendly green
WARNING = "#C77C1E"
ERROR = "#B3261E"                    # M3 error red
INFO = BURGUNDY

# Semantic aliases (match old theme.py names for the compat shim)
PRIMARY = BURGUNDY
PRIMARY_DARK = BURGUNDY_DARK
ACCENT = ORANGE
BACKGROUND = CREAM
SURFACE = BONE
TEXT_PRIMARY = INK
TEXT_SECONDARY = INK_500
WARNING_OLD = WARNING
SUCCESS_OLD = SUCCESS
ON_SURFACE = INK


def color_scheme() -> ft.ColorScheme:
    """Brand-aware Material 3 ColorScheme for page.theme."""
    return ft.ColorScheme(
        primary=BURGUNDY,
        on_primary=BONE,
        primary_container=BURGUNDY_LIGHT,
        on_primary_container=BONE,
        secondary=ORANGE,
        on_secondary=INK,
        secondary_container=ORANGE_TINT,
        on_secondary_container=INK,
        tertiary=GOLD,
        on_tertiary=INK,
        tertiary_container=BURGUNDY_TINT,
        on_tertiary_container=BURGUNDY,
        error=ERROR,
        on_error=BONE,
        error_container="#F9DEDC",
        on_error_container=ERROR,
        background=CREAM,
        on_background=INK,
        surface=BONE,
        on_surface=INK,
        surface_variant=BURGUNDY_TINT,
        on_surface_variant=INK_500,
        outline=OUTLINE,
        outline_variant=OUTLINE_VARIANT,
        shadow=ft.Colors.with_opacity(0.12, INK),
        scrim=ft.Colors.with_opacity(0.5, INK),
        inverse_surface=INK,
        on_inverse_surface=BONE,
        inverse_primary=ORANGE,
        surface_tint=BURGUNDY,
    )
