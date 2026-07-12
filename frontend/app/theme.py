# Paleta base de la marca MitrufelyPOS
PRIMARY = "#2E7D32"
PRIMARY_DARK = "#1B5E20"
ACCENT = "#FF6F00"
BACKGROUND = "#F5F5F5"
SURFACE = "#FFFFFF"
ERROR = "#D32F2F"
WARNING = "#FBC02D"
SUCCESS = "#388E3C"
INFO = "#1976D2"
TEXT_PRIMARY = "#212121"
TEXT_SECONDARY = "#757575"
# Color de texto/icono sobre fondos claros (p.ej. SnackBar warning)
ON_SURFACE = "#212121"

# --- Constantes auxiliares de estilo (unifican el aspecto entre vistas) ---
CARD_RADIUS = 12  # radio estandar de tarjetas y contenedores
CARD_PADDING = 20  # padding interior estandar de tarjetas
SECTION_PADDING = 30  # padding del area de contenido principal del dashboard

import flet as ft  # noqa: E402


def card_shadow():
    """Sombra suave estandar para tarjetas y contenedores elevados."""
    return ft.BoxShadow(
        spread_radius=1,
        blur_radius=10,
        color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK),
    )
