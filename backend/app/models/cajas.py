from sqlalchemy import Column, Integer, String, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base


class Caja(Base):
    __tablename__ = "cajas"

    id_caja = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), nullable=False)
    estado = Column(Boolean, nullable=False, default=True)

    turnos = relationship("TurnoCaja", back_populates="caja")
