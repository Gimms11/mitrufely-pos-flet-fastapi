"""COMPATIBILITY SHIM — do not import from here in new code.

Re-exports the legacy token names (PRIMARY, ACCENT, ...) pointing at the NEW
Mitrufely design-system tokens so existing view imports keep working during
the Phase 4 migration. This file is DELETED at the end of Phase 4.

New code MUST import from `app.design_system`.
"""
import flet as ft
from app.design_system import (
    BURGUNDY as PRIMARY,
    BURGUNDY_DARK as PRIMARY_DARK,
    ORANGE as ACCENT,
    CREAM as BACKGROUND,
    BONE as SURFACE,
    INK as TEXT_PRIMARY,
    INK_500 as TEXT_SECONDARY,
    INK as ON_SURFACE,
    ERROR,
    WARNING,
    SUCCESS,
    BURGUNDY as INFO,
)
from app.design_system import RADIUS_MD as CARD_RADIUS
from app.design_system import CARD_PADDING
from app.design_system import SECTION_PADDING


def card_shadow():
    """Sombra suave estandar (compat). New code: use ELEVATION_1."""
    from app.design_system import ELEVATION_1
    return ELEVATION_1[0]


__all__ = [
    "PRIMARY", "PRIMARY_DARK", "ACCENT", "BACKGROUND", "SURFACE", "ERROR",
    "WARNING", "SUCCESS", "INFO", "TEXT_PRIMARY", "TEXT_SECONDARY", "ON_SURFACE",
    "CARD_RADIUS", "CARD_PADDING", "SECTION_PADDING", "card_shadow",
]
