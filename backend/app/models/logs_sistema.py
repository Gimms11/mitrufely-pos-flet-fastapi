from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class LogSistema(Base):
    __tablename__ = "logs_sistema"

    id_log = Column(Integer, primary_key=True, autoincrement=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), index=True)
    modulo = Column(String(100), nullable=False, index=True)
    accion = Column(String(150), nullable=False)
    detalle = Column(Text)
    ip_origen = Column(String(45))
    fecha = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    usuario = relationship("Usuario", back_populates="logs")
