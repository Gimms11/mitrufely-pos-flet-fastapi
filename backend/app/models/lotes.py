from datetime import datetime
from sqlalchemy import Column, Integer, DateTime, Enum, Boolean, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import EstadoLote


class Lote(Base):
    __tablename__ = "lotes"

    id_lote = Column(Integer, primary_key=True, autoincrement=True)
    id_producto = Column(
        Integer, ForeignKey("productos.id_producto"), nullable=False, index=True
    )
    fecha_ingreso = Column(DateTime, default=datetime.utcnow)
    fecha_vencimiento = Column(DateTime, index=True)
    cantidad_inicial = Column(Integer, nullable=False)
    stock_actual = Column(Integer, nullable=False)
    estado = Column(Enum(EstadoLote, name="estado_lote_enum"))
    is_deleted = Column(Boolean, nullable=False, default=False)

    producto = relationship("Producto", back_populates="lotes")
    kardex_movimientos = relationship("KardexInventario", back_populates="lote")
