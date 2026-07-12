from datetime import datetime
from sqlalchemy import Column, Integer, Numeric, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import EstadoTurno


class TurnoCaja(Base):
    __tablename__ = "turnos_caja"

    id_turno = Column(Integer, primary_key=True, autoincrement=True)
    id_caja = Column(Integer, ForeignKey("cajas.id_caja"), nullable=False, index=True)
    id_usuario = Column(
        Integer, ForeignKey("usuarios.id_usuario"), nullable=False, index=True
    )
    fecha_apertura = Column(DateTime, default=datetime.utcnow)
    fecha_cierre = Column(DateTime)
    saldo_inicial = Column(Numeric(10, 2))
    saldo_final_real = Column(Numeric(10, 2))
    estado = Column(Enum(EstadoTurno, name="estado_turno_enum"), nullable=False)

    caja = relationship("Caja", back_populates="turnos")
    usuario = relationship("Usuario", back_populates="turnos")
    movimientos = relationship(
        "MovimientoCaja", back_populates="turno", cascade="all, delete-orphan"
    )
    ventas = relationship("Venta", back_populates="turno")
