from datetime import datetime
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Enum,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import TipoDocumentoFiscal


class Documento(Base):
    __tablename__ = "documentos"
    __table_args__ = (
        UniqueConstraint(
            "numero_serie", "numero_correlativo", name="uq_documento_serie_correlativo"
        ),
    )

    id_documento = Column(Integer, primary_key=True, autoincrement=True)
    id_venta = Column(
        Integer, ForeignKey("ventas.id_venta"), unique=True, nullable=False, index=True
    )
    tipo_documento = Column(
        Enum(TipoDocumentoFiscal, name="tipo_documento_fiscal_enum")
    )
    numero_serie = Column(String(20), nullable=False)
    numero_correlativo = Column(String(20), nullable=False)
    receptor_numero = Column(String(20), nullable=False)
    receptor_nombre = Column(String(255), nullable=False)
    receptor_direccion = Column(String(255))
    url_archivo = Column(String(500))
    fecha_generacion = Column(DateTime, nullable=False, default=datetime.utcnow)

    venta = relationship("Venta", back_populates="documento")
