from sqlalchemy import Column, Integer, String, Text, Numeric, Boolean, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class Producto(Base):
    __tablename__ = "productos"

    id_producto = Column(Integer, primary_key=True, autoincrement=True)
    id_categoria = Column(Integer, ForeignKey("categorias.id_categoria"), index=True)
    nombre = Column(String(150), nullable=False)
    descripcion = Column(Text)
    precio = Column(Numeric(10, 2), nullable=False)
    stock_actual = Column(Integer, nullable=False, default=0)
    stock_minimo = Column(Integer)
    imagen_url = Column(String(500))
    estado = Column(Boolean, nullable=False, default=True)

    categoria = relationship("Categoria", back_populates="productos")
    lotes = relationship("Lote", back_populates="producto")
    detalles_venta = relationship("DetalleVenta", back_populates="producto")
    kardex_movimientos = relationship("KardexInventario", back_populates="producto")
