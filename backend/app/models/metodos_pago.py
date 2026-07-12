from sqlalchemy import Column, Integer, String, Numeric, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import TipoPago


class MetodoPago(Base):
    __tablename__ = "metodos_pago"

    id_pago = Column(Integer, primary_key=True, autoincrement=True)
    id_venta = Column(
        Integer, ForeignKey("ventas.id_venta"), nullable=False, index=True
    )
    tipo_pago = Column(Enum(TipoPago, name="tipo_pago_enum"))
    monto = Column(Numeric(10, 2), nullable=False)
    numero_operacion = Column(String(100))

    venta = relationship("Venta", back_populates="metodos_pago")
