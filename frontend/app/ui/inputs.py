"""Branded form inputs. Replace repeated border_color=PRIMARY/focused_border_color blocks."""
import flet as ft
from app.design_system import BURGUNDY, BURGUNDY_DARK, ERROR, INK_500, RADIUS_MD
from app.widgets.forms import (validate_money, validate_dni, validate_ruc,
                               validate_required, validate_int)


class FormField(ft.TextField):
    """Standard branded text field. Default border uses outline tokens; focus -> burgundy."""
    def __init__(self, label, *, value="", password=False, can_reveal=False, prefix_icon=None,
                 width=None, on_change=None, on_submit=None, required=False, hint=None,
                 multiline=False, max_lines=None, max_length=None, keyboard_type=None):
        super().__init__(
            label=label, value=value, password=password, can_reveal_password=can_reveal,
            prefix_icon=prefix_icon, width=width, on_change=on_change, on_submit=on_submit,
            hint_text=hint, multiline=multiline, max_lines=max_lines, max_length=max_length,
            keyboard_type=keyboard_type,
            border_color="transparent", focused_border_color=BURGUNDY,
            border_radius=RADIUS_MD, text_size=14, label_style=ft.TextStyle(size=13, color=INK_500),
            text_style=ft.TextStyle(size=14),
            # NOTE: flet 0.25.2 has no error_border_color / focused_error_border_color.
            # Error state is driven by `error_text` (uses theme error color) plus
            # app.widgets.forms.mark_field_error() which sets border_color=ERROR.
        )
        self._required = required


class MoneyField(FormField):
    def __init__(self, label="Monto", *, value="", width=None, on_change=None,
                 required=True, min_val=0.0):
        super().__init__(label, value=value, width=width, on_change=on_change,
                         required=required, prefix_icon=ft.Icons.PAYMENTS,
                         keyboard_type=ft.KeyboardType.NUMBER)
        self._min = min_val

    def validate(self):
        return validate_money(self.value or "", self.label, self._min)


class DniField(FormField):
    def __init__(self, label="DNI", *, value="", width=None, on_change=None, required=True):
        super().__init__(label, value=value, width=width, on_change=on_change, required=required,
                         prefix_icon=ft.Icons.BADGE, keyboard_type=ft.KeyboardType.NUMBER,
                         max_length=8)

    def validate(self):
        return validate_dni(self.value or "")


class RucField(FormField):
    def __init__(self, label="RUC", *, value="", width=None, on_change=None, required=True):
        super().__init__(label, value=value, width=width, on_change=on_change, required=required,
                         prefix_icon=ft.Icons.APARTMENT, keyboard_type=ft.KeyboardType.NUMBER,
                         max_length=11)

    def validate(self):
        return validate_ruc(self.value or "")


class IntField(FormField):
    def __init__(self, label, *, value="", width=None, on_change=None, min_val=None, max_val=None):
        super().__init__(label, value=value, width=width, on_change=on_change,
                         keyboard_type=ft.KeyboardType.NUMBER)
        self._min, self._max = min_val, max_val

    def validate(self):
        return validate_int(self.value or "", self.label, self._min, self._max)


def brand_date_picker(value=None, on_change=None, first_date=None, last_date=None):
    """Returns an ft.DatePicker. Brand styling comes from Theme.date_picker_theme.
    Caller must page.open(...) it.

    NOTE: flet 0.25.2's DatePicker setter for first_date/last_date calls .isoformat()
    unconditionally, so passing None crashes. We only forward them when provided.
    """
    kwargs = dict(value=value, on_change=on_change,
                  date_picker_entry_mode=ft.DatePickerEntryMode.INPUT)
    if first_date is not None:
        kwargs["first_date"] = first_date
    if last_date is not None:
        kwargs["last_date"] = last_date
    return ft.DatePicker(**kwargs)


class BrandDatePickerButton(ft.TextButton):
    """Button that opens a brand-styled date picker. Text shows the selected value."""
    def __init__(self, label, *, page, value=None, on_pick=None):
        self._page = page
        self._on_pick = on_pick
        self._display = ft.Text(value or label, color=BURGUNDY)
        super().__init__(content=self._display, icon=ft.Icons.CALENDAR_MONTH,
                         on_click=self._open,
                         style=ft.ButtonStyle(side=ft.BorderSide(1, BURGUNDY),
                                              shape=ft.RoundedRectangleBorder(radius=RADIUS_MD)))
        self._value = value

    def _open(self, e):
        dp = ft.DatePicker(value=self._value, on_change=self._handle)
        self._page.open(dp)

    def _handle(self, e):
        self._value = e.control.value
        self._display.value = str(self._value)
        self.update()
        if self._on_pick:
            self._on_pick(e.control.value)
