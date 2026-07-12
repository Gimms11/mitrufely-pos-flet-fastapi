def safe_float(val, default=0.0) -> float:
    """Convierte un valor de forma segura a float, manejando None, strings y errores de tipo."""
    if val is None:
        return default
    try:
        return float(val)
    except (ValueError, TypeError):
        return default

def format_money(val, prefix="S/. ") -> str:
    """Formatea un valor a representación monetaria segura (S/. XX.XX)."""
    return f"{prefix}{safe_float(val):.2f}"
