import enum


class TipoDocumentoCliente(str, enum.Enum):
    DNI = "DNI"
    CE = "CE"
    PASAPORTE = "PASAPORTE"


class Sexo(str, enum.Enum):
    M = "M"
    F = "F"
    SIN_ESPECIFICAR = "-"


class EstadoLote(str, enum.Enum):
    ACTIVO = "ACTIVO"
    AGOTADO = "AGOTADO"
    VENCIDO = "VENCIDO"


class TipoEntrega(str, enum.Enum):
    TIENDA = "TIENDA"
    DELIVERY = "DELIVERY"


class EstadoVenta(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    PAGADO = "PAGADO"
    ENTREGADO = "ENTREGADO"
    ANULADO = "ANULADO"


class EstadoPago(str, enum.Enum):
    PENDIENTE = "PENDIENTE"
    PARCIAL = "PARCIAL"
    PAGADO = "PAGADO"


class TipoDetalle(str, enum.Enum):
    PRODUCTO = "PRODUCTO"
    PROMOCION = "PROMOCION"


class TipoPago(str, enum.Enum):
    EFECTIVO = "EFECTIVO"
    YAPE = "YAPE"
    PLIN = "PLIN"
    TRANSFERENCIA = "TRANSFERENCIA"


class TipoDocumentoFiscal(str, enum.Enum):
    BOLETA = "BOLETA"
    FACTURA = "FACTURA"


class TipoMovimientoKardex(str, enum.Enum):
    INGRESO = "INGRESO"
    VENTA = "VENTA"
    MERMA = "MERMA"
    AJUSTE = "AJUSTE"


class EstadoTurno(str, enum.Enum):
    ABIERTO = "ABIERTO"
    CERRADO = "CERRADO"


class TipoMovimientoCaja(str, enum.Enum):
    INGRESO = "INGRESO"
    EGRESO = "EGRESO"


class TipoMovimientoPuntos(str, enum.Enum):
    ACUMULACION = "ACUMULACION"
    CANJE = "CANJE"
    AJUSTE = "AJUSTE"
    EXPIRACION = "EXPIRACION"
    REVERSO = "REVERSO"
