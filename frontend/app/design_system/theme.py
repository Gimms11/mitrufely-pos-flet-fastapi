"""Assembles the full ft.Theme from colors + typography + scale."""
import flet as ft
from app.design_system.colors import (
    color_scheme, BURGUNDY, BURGUNDY_DARK, ORANGE, CREAM, BONE, INK,
    INK_500, OUTLINE, OUTLINE_VARIANT, GOLD, ERROR, SUCCESS,
    ORANGE_TINT, BURGUNDY_TINT,
)
from app.design_system.typography import text_theme, BODY, DISPLAY
from app.design_system.scale import RADIUS_MD, RADIUS_LG, SP_1, SP_2


def build_theme() -> ft.Theme:
    return ft.Theme(
        color_scheme=color_scheme(),
        text_theme=text_theme(),
        font_family=BODY,
        use_material3=True,
        scaffold_bgcolor=CREAM,
        canvas_color=CREAM,
        card_color=BONE,
        dialog_bgcolor=BONE,
        divider_color=OUTLINE_VARIANT,
        shadow_color=ft.Colors.with_opacity(0.12, INK),
        primary_color=BURGUNDY,
        card_theme=ft.CardTheme(color=BONE, elevation=1,
                                shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)),
        dialog_theme=ft.DialogTheme(bgcolor=BONE, elevation=2, title_text_style=ft.TextStyle(
            font_family=DISPLAY, size=20, weight=ft.FontWeight.W_600, color=INK)),
        snackbar_theme=ft.SnackBarTheme(bgcolor=INK, content_text_style=ft.TextStyle(color=BONE),
                                        behavior=ft.SnackBarBehavior.FLOATING,
                                        shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)),
        tabs_theme=ft.TabsTheme(indicator_color=ORANGE, label_color=BURGUNDY,
                                unselected_label_color=INK_500, divider_color=OUTLINE_VARIANT),
        divider_theme=ft.DividerTheme(color=OUTLINE_VARIANT, thickness=1),
        scrollbar_theme=ft.ScrollbarTheme(thickness=8, radius=8, thumb_color=OUTLINE,
                                          track_visibility=False),
        data_table_theme=ft.DataTableTheme(
            heading_row_color={ft.ControlState.DEFAULT: BURGUNDY},
            heading_text_style=ft.TextStyle(color=BONE, weight=ft.FontWeight.W_600,
                                            size=13, font_family=BODY),
            data_text_style=ft.TextStyle(color=INK, size=13, font_family=BODY),
            data_row_min_height=44, data_row_max_height=52,
            divider_thickness=1, column_spacing=24, horizontal_margin=16,
            decoration=ft.BoxDecoration(bgcolor=BONE,
                                        border=ft.border.all(1, OUTLINE_VARIANT),
                                        border_radius=ft.border_radius.all(RADIUS_MD)),
        ),
        date_picker_theme=ft.DatePickerTheme(
            bgcolor=BONE, header_bgcolor=BURGUNDY, header_foreground_color=BONE,
            today_bgcolor={ft.ControlState.DEFAULT: ORANGE_TINT},
            day_foreground_color={ft.ControlState.SELECTED: BONE},
            shape=ft.RoundedRectangleBorder(radius=RADIUS_LG),
            cancel_button_style=ft.ButtonStyle(color=BURGUNDY),
            confirm_button_style=ft.ButtonStyle(bgcolor=BURGUNDY, color=BONE),
        ),
        page_transitions=ft.PageTransitionsTheme(
            windows=ft.PageTransitionTheme.FADE_UPWARDS,
            linux=ft.PageTransitionTheme.FADE_UPWARDS,
            macos=ft.PageTransitionTheme.FADE_UPWARDS,
        ),
        tooltip_theme=ft.TooltipTheme(
            decoration=ft.BoxDecoration(bgcolor=BURGUNDY_DARK),
            text_style=ft.TextStyle(color=BONE, size=12),
        ),
        chip_theme=ft.ChipTheme(bgcolor=CREAM, selected_color=BURGUNDY_TINT,
                                label_text_style=ft.TextStyle(color=INK, size=13)),
    )
