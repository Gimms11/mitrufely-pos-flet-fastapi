from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class Usuario(Base):
    __tablename__ = "usuarios"
    __table_args__ = {"comment": "Usuarios del sistema con roles"}

    id_usuario = Column(Integer, primary_key=True, autoincrement=True)
    id_rol = Column(Integer, ForeignKey("roles.id_rol"), nullable=False)
    nombres = Column(String(100), nullable=False)
    apellidos = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    telefono = Column(String(20))
    estado = Column(Boolean, nullable=False, default=True)
    fecha_creacion = Column(DateTime, nullable=False, default=datetime.utcnow)
    ultimo_acceso = Column(DateTime)

    rol = relationship("Rol", back_populates="usuarios")
    ventas = relationship(
        "Venta", back_populates="cajero", foreign_keys="Venta.id_usuario_cajero"
    )
    turnos = relationship("TurnoCaja", back_populates="usuario")
    kardex_movimientos = relationship("KardexInventario", back_populates="usuario")
    logs = relationship("LogSistema", back_populates="usuario")
    movimientos_puntos = relationship("MovimientoPuntos", back_populates="usuario")
