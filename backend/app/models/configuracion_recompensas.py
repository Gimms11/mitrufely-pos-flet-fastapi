from sqlalchemy import Column, Integer, Numeric, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base


class ConfiguracionRecompensas(Base):
    __tablename__ = "configuracion_recompensas"

    id_config = Column(Integer, primary_key=True, autoincrement=True)
    tasa_conversion = Column(Numeric(10, 2), nullable=False)
    limite_puntos_billetera = Column(Integer, nullable=False)
    dias_expiracion = Column(Integer, nullable=False)
    estado = Column(Boolean, nullable=False, default=True)

    movimientos_puntos = relationship(
        "MovimientoPuntos", back_populates="configuracion"
    )
