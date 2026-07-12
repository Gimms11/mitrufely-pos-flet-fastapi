from sqlalchemy import Column, Integer, String, Numeric, DateTime, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base


class Promocion(Base):
    __tablename__ = "promociones"

    id_promocion = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(150))
    porcentaje_descuento = Column(Numeric(5, 2))
    costo_puntos = Column(Integer, nullable=False, default=0)
    fecha_inicio = Column(DateTime)
    fecha_fin = Column(DateTime)
    estado = Column(Boolean, nullable=False, default=True)

    ventas = relationship("Venta", back_populates="promocion")
