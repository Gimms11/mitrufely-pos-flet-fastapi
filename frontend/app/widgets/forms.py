"""Utilidades de validacion de formularios con feedback visual en tiempo real.

Provee:
- mark_field_ok(field):    el campo pasa la validacion (borde verde sutil).
- mark_field_error(field): el campo no pasa (borde rojo + texto de error).
- clear_field(field):      vuelve el campo a su estado neutro.
- money / int / required:  parsers/validadores reutilizables que devuelven
                           (valor, mensaje_error).

Estos helpers dejan de lado el patron anterior donde un formulario vacio solo
mostraba un error generico al hacer submit. Ahora cada campo invalido se
resalta en rojo y muestra su propio mensaje, en el momento.
"""

import flet as ft
from app.design_system import BURGUNDY as PRIMARY, ERROR, SUCCESS

_NEUTRAL_BORDER = PRIMARY


def _safe_update(control: ft.Control):
    """Actualiza un control sin fallar si aun no esta adjunto a la pagina."""
    try:
        control.update()
    except Exception:
        pass


def clear_field(field: ft.TextField | ft.Dropdown, error_text: ft.Text | None = None):
    """Devuelve un campo a su estado neutro (sin indicador de error/exito)."""
    field.error_text = None
    field.border_color = _NEUTRAL_BORDER
    if error_text is not None:
        error_text.value = ""
    _safe_update(field)
    if error_text is not None:
        _safe_update(error_text)


def mark_field_error(field: ft.TextField | ft.Dropdown, message: str, error_text: ft.Text | None = None):
    """Marca un campo como invalido: borde rojo y mensaje bajo el campo."""
    field.error_text = message
    field.border_color = ERROR
    if error_text is not None:
        error_text.value = message
        error_text.color = ERROR
    _safe_update(field)
    if error_text is not None:
        _safe_update(error_text)


def mark_field_ok(field: ft.TextField | ft.Dropdown):
    """Marca un campo como valido (borde verde sutil)."""
    field.error_text = None
    field.border_color = SUCCESS
    _safe_update(field)


# --- Validadores reutilizables. Devuelven (valor_parseado, mensaje_error) ---

def validate_required(value: str, label: str):
    """Campo obligatorio no vacio."""
    v = (value or "").strip()
    if not v:
        return None, f"{label} es obligatorio."
    return v, ""


def validate_int(value: str, label: str, min_val: int = None, max_val: int = None):
    """Entero opcionalmente acotado. Asume que ya se valido 'required' si aplica."""
    v = (value or "").strip()
    if not v:
        return None, ""  # vacio = no aplica (usar validate_required antes si es obligatorio)
    try:
        n = int(v)
    except ValueError:
        return None, f"{label} debe ser un numero entero."
    if min_val is not None and n < min_val:
        return None, f"{label} debe ser >= {min_val}."
    if max_val is not None and n > max_val:
        return None, f"{label} debe ser <= {max_val}."
    return n, ""


def validate_money(value: str, label: str, min_val: float = 0.0):
    """Monto decimal positivo. min_val por defecto 0 (debe ser positivo)."""
    v = (value or "").strip()
    if not v:
        return None, f"{label} es obligatorio."
    v = v.replace(",", ".")  # tolerancia a coma decimal
    try:
        n = float(v)
    except ValueError:
        return None, f"{label} debe ser un monto numerico valido."
    if n < min_val:
        return None, f"{label} debe ser mayor o igual a {min_val:.2f}."
    return n, ""


def validate_dni(value: str):
    v = (value or "").strip()
    if not v:
        return None, "El DNI es obligatorio."
    if not v.isdigit() or len(v) != 8:
        return None, "El DNI debe tener exactamente 8 digitos."
    return v, ""


def validate_ruc(value: str):
    v = (value or "").strip()
    if not v:
        return None, "El RUC es obligatorio."
    if not v.isdigit() or len(v) != 11:
        return None, "El RUC debe tener exactamente 11 digitos."
    return v, ""


def validate_email(value: str):
    """Email opcional: vacio vale, pero si se ingresa debe ser valido."""
    v = (value or "").strip()
    if not v:
        return None, ""  # opcional
    if "@" not in v or "." not in v.split("@")[-1]:
        return None, "El email no tiene un formato valido."
    return v, ""


def validate_date(value: str, label: str = "La fecha"):
    """Fecha en formato AAAA-MM-DD. Vacia = no aplica (opcional)."""
    import datetime
    v = (value or "").strip()
    if not v:
        return None, ""
    try:
        return datetime.datetime.strptime(v, "%Y-%m-%d").date().isoformat(), ""
    except ValueError:
        return None, f"{label} debe tener formato AAAA-MM-DD."
