from sqlalchemy import Column, Integer, String, Date, Enum, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import TipoDocumentoCliente, Sexo


class Cliente(Base):
    __tablename__ = "clientes"

    id_cliente = Column(Integer, primary_key=True, autoincrement=True)
    tipo_documento = Column(
        Enum(TipoDocumentoCliente, name="tipo_documento_cliente_enum")
    )
    numero_documento = Column(String(20), unique=True, nullable=False, index=True)
    nombres = Column(String(100), nullable=False)
    apellido_paterno = Column(String(100), nullable=False)
    apellido_materno = Column(String(100), nullable=False)
    fecha_nacimiento = Column(Date)
    sexo = Column(Enum(Sexo, name="sexo_enum"))
    direccion = Column(String(255))
    email = Column(String(150))
    telefono = Column(String(20))
    referencia = Column(String(255))
    puntos_actuales = Column(Integer, nullable=False, default=0)
    is_deleted = Column(Boolean, nullable=False, default=False)

    ventas = relationship("Venta", back_populates="cliente")
    movimientos_puntos = relationship("MovimientoPuntos", back_populates="cliente")
