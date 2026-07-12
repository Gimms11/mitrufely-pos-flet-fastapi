from datetime import datetime
from sqlalchemy import Column, Integer, Text, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import TipoMovimientoPuntos


class MovimientoPuntos(Base):
    __tablename__ = "movimientos_puntos"

    id_movimiento_punto = Column(Integer, primary_key=True, autoincrement=True)
    id_cliente = Column(
        Integer, ForeignKey("clientes.id_cliente"), nullable=False, index=True
    )
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"))
    id_venta = Column(Integer, ForeignKey("ventas.id_venta"), index=True)
    id_detalle = Column(Integer, ForeignKey("detalles_venta.id_detalle"), index=True)
    id_config = Column(
        Integer, ForeignKey("configuracion_recompensas.id_config"), index=True
    )
    tipo_movimiento = Column(
        Enum(TipoMovimientoPuntos, name="tipo_movimiento_puntos_enum"), nullable=False
    )
    cantidad = Column(Integer, nullable=False)
    saldo_puntos_resultante = Column(Integer, nullable=False)
    fecha_movimiento = Column(DateTime, nullable=False, default=datetime.utcnow)
    fecha_expiracion = Column(DateTime)
    justificacion = Column(Text)

    cliente = relationship("Cliente", back_populates="movimientos_puntos")
    usuario = relationship("Usuario", back_populates="movimientos_puntos")
    venta = relationship("Venta", back_populates="movimientos_puntos")
    detalle_venta = relationship("DetalleVenta", back_populates="movimientos_puntos")
    configuracion = relationship(
        "ConfiguracionRecompensas", back_populates="movimientos_puntos"
    )
