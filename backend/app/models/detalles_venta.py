from sqlalchemy import Column, Integer, Numeric, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.models.enums import TipoDetalle


class DetalleVenta(Base):
    __tablename__ = "detalles_venta"

    id_detalle = Column(Integer, primary_key=True, autoincrement=True)
    id_venta = Column(
        Integer, ForeignKey("ventas.id_venta"), nullable=False, index=True
    )
    id_producto = Column(
        Integer, ForeignKey("productos.id_producto"), nullable=False, index=True
    )
    tipo_detalle = Column(Enum(TipoDetalle, name="tipo_detalle_enum"))
    cantidad = Column(Integer, nullable=False)
    precio_unitario = Column(Numeric(10, 2), nullable=False)
    subtotal = Column(Numeric(10, 2), nullable=False)

    venta = relationship("Venta", back_populates="detalles")
    producto = relationship("Producto", back_populates="detalles_venta")
    kardex_movimiento = relationship(
        "KardexInventario", back_populates="detalle_venta", uselist=False
    )
    movimientos_puntos = relationship(
        "MovimientoPuntos", back_populates="detalle_venta"
    )
