from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import TipoMovimientoKardex


class KardexInventario(Base):
    __tablename__ = "kardex_inventario"

    id_movimiento = Column(Integer, primary_key=True, autoincrement=True)
    id_producto = Column(
        Integer, ForeignKey("productos.id_producto"), nullable=False, index=True
    )
    id_lote = Column(Integer, ForeignKey("lotes.id_lote"), index=True)
    id_detalle = Column(Integer, ForeignKey("detalles_venta.id_detalle"), index=True)
    id_usuario = Column(Integer, ForeignKey("usuarios.id_usuario"), nullable=False)
    tipo_movimiento = Column(
        Enum(TipoMovimientoKardex, name="tipo_movimiento_kardex_enum"), nullable=False
    )
    cantidad = Column(Integer, nullable=False)
    justificacion = Column(Text)
    fecha_movimiento = Column(DateTime, nullable=False, default=datetime.utcnow)

    producto = relationship("Producto", back_populates="kardex_movimientos")
    lote = relationship("Lote", back_populates="kardex_movimientos")
    detalle_venta = relationship("DetalleVenta", back_populates="kardex_movimiento")
    usuario = relationship("Usuario", back_populates="kardex_movimientos")
