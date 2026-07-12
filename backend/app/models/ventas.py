from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    Numeric,
    DateTime,
    Enum,
    ForeignKey,
    Index,
)
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import TipoEntrega, EstadoVenta, EstadoPago


class Venta(Base):
    __tablename__ = "ventas"

    id_venta = Column(Integer, primary_key=True, autoincrement=True)
    id_cliente = Column(Integer, ForeignKey("clientes.id_cliente"), index=True)
    id_usuario_cajero = Column(
        Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True
    )
    id_turno = Column(
        Integer, ForeignKey("turnos_caja.id_turno"), nullable=True, index=True
    )
    id_promocion = Column(Integer, ForeignKey("promociones.id_promocion"), index=True)
    tipo_entrega = Column(Enum(TipoEntrega, name="tipo_entrega_enum"))
    estado = Column(Enum(EstadoVenta, name="estado_venta_enum"), index=True)
    estado_pago = Column(Enum(EstadoPago, name="estado_pago_enum"))
    subtotal_productos = Column(Numeric(10, 2), nullable=False, default=0)
    costo_envio = Column(Numeric(10, 2), nullable=False, default=0)
    total_igv = Column(Numeric(10, 2), nullable=False, default=0)
    total = Column(Numeric(10, 2), nullable=False)
    direccion_envio = Column(String(255))
    referencia_envio = Column(String(255))
    puntos_ganados = Column(Integer, nullable=False, default=0)
    puntos_utilizados = Column(Integer, nullable=False, default=0)
    fecha_venta = Column(DateTime, nullable=False, default=datetime.utcnow)

    cliente = relationship(
        "Cliente", back_populates="ventas", foreign_keys=[id_cliente]
    )
    cajero = relationship(
        "Usuario", back_populates="ventas", foreign_keys=[id_usuario_cajero]
    )
    turno = relationship("TurnoCaja", back_populates="ventas")
    promocion = relationship("Promocion", back_populates="ventas")
    detalles = relationship(
        "DetalleVenta", back_populates="venta", cascade="all, delete-orphan"
    )
    metodos_pago = relationship(
        "MetodoPago", back_populates="venta", cascade="all, delete-orphan"
    )
    documento = relationship(
        "Documento", back_populates="venta", uselist=False, cascade="all, delete-orphan"
    )
    historial_estados = relationship(
        "HistorialEstadoVenta", back_populates="venta", cascade="all, delete-orphan"
    )
    movimientos_puntos = relationship("MovimientoPuntos", back_populates="venta")
