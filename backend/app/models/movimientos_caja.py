from datetime import datetime
from sqlalchemy import Column, Integer, Numeric, Text, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import TipoMovimientoCaja


class MovimientoCaja(Base):
    __tablename__ = "movimientos_caja"

    id_movimiento_caja = Column(Integer, primary_key=True, autoincrement=True)
    id_turno = Column(
        Integer, ForeignKey("turnos_caja.id_turno"), nullable=False, index=True
    )
    tipo = Column(
        Enum(TipoMovimientoCaja, name="tipo_movimiento_caja_enum"), nullable=False
    )
    monto = Column(Numeric(10, 2), nullable=False)
    descripcion = Column(Text)
    fecha = Column(DateTime, nullable=False, default=datetime.utcnow)

    turno = relationship("TurnoCaja", back_populates="movimientos")
