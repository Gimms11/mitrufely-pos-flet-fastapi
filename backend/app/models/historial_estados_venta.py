from datetime import datetime
from sqlalchemy import Column, Integer, Numeric, Enum, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import EstadoVenta


class HistorialEstadoVenta(Base):
    __tablename__ = "historial_estados_venta"

    id_historial = Column(Integer, primary_key=True, autoincrement=True)
    id_venta = Column(
        Integer, ForeignKey("ventas.id_venta"), nullable=False, index=True
    )
    estado = Column(Enum(EstadoVenta, name="estado_venta_enum"), nullable=False)
    fecha_cambio = Column(DateTime, nullable=False, default=datetime.utcnow)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)

    venta = relationship("Venta", back_populates="historial_estados")
