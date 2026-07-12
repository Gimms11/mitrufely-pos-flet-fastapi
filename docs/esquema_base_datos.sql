-- =====================================================
-- ENUMS
-- =====================================================
CREATE TYPE tipo_documento_cliente_enum AS ENUM ('DNI', 'CE', 'PASAPORTE');
CREATE TYPE sexo_enum AS ENUM ('M', 'F', '-');
CREATE TYPE estado_lote_enum AS ENUM ('ACTIVO', 'AGOTADO', 'VENCIDO');
CREATE TYPE tipo_entrega_enum AS ENUM ('TIENDA', 'DELIVERY');
CREATE TYPE estado_venta_enum AS ENUM ('PENDIENTE', 'PAGADO', 'ENTREGADO', 'ANULADO');
CREATE TYPE estado_pago_enum AS ENUM ('PENDIENTE', 'PARCIAL', 'PAGADO');
CREATE TYPE tipo_detalle_enum AS ENUM ('PRODUCTO', 'PROMOCION');
CREATE TYPE tipo_pago_enum AS ENUM ('EFECTIVO', 'YAPE', 'PLIN', 'TRANSFERENCIA');
CREATE TYPE tipo_documento_fiscal_enum AS ENUM ('BOLETA', 'FACTURA');
CREATE TYPE tipo_movimiento_kardex_enum AS ENUM ('INGRESO', 'VENTA', 'MERMA', 'AJUSTE');
CREATE TYPE estado_turno_enum AS ENUM ('ABIERTO', 'CERRADO');
CREATE TYPE tipo_movimiento_caja_enum AS ENUM ('INGRESO', 'EGRESO');
CREATE TYPE tipo_movimiento_puntos_enum AS ENUM ('ACUMULACION', 'CANJE', 'AJUSTE', 'EXPIRACION', 'REVERSO');

-- =====================================================
-- SEGURIDAD
-- =====================================================
CREATE TABLE roles (
    id_rol SERIAL PRIMARY KEY,
    nombre VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE usuarios (
    id_usuario SERIAL PRIMARY KEY,
    id_rol INTEGER NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    telefono VARCHAR(20),
    estado BOOLEAN NOT NULL,
    fecha_creacion TIMESTAMP NOT NULL,
    ultimo_acceso TIMESTAMP,
    CONSTRAINT fk_usuario_rol FOREIGN KEY (id_rol) REFERENCES roles(id_rol)
);
CREATE INDEX idx_usuarios_rol ON usuarios(id_rol);

-- =====================================================
-- CLIENTES
-- =====================================================
CREATE TABLE clientes (
    id_cliente SERIAL PRIMARY KEY,
    tipo_documento tipo_documento_cliente_enum,
    numero_documento VARCHAR(20) UNIQUE NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellido_paterno VARCHAR(100) NOT NULL,
    apellido_materno VARCHAR(100) NOT NULL,
    fecha_nacimiento DATE,
    sexo sexo_enum,
    direccion VARCHAR(255),
    email VARCHAR(150),
    telefono VARCHAR(20),
    referencia VARCHAR(255),
    puntos_actuales INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_clientes_numero_documento ON clientes(numero_documento);

-- =====================================================
-- CATEGORIAS
-- =====================================================
CREATE TABLE categorias (
    id_categoria SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT
);

-- =====================================================
-- PRODUCTOS
-- =====================================================
CREATE TABLE productos (
    id_producto SERIAL PRIMARY KEY,
    id_categoria INTEGER,
    nombre VARCHAR(150) NOT NULL,
    descripcion TEXT,
    precio DECIMAL(10,2) NOT NULL,
    stock_actual INTEGER NOT NULL,
    stock_minimo INTEGER,
    imagen_url VARCHAR(500),
    estado BOOLEAN NOT NULL,
    CONSTRAINT fk_producto_categoria FOREIGN KEY (id_categoria) REFERENCES categorias(id_categoria)
);
CREATE INDEX idx_productos_categoria ON productos(id_categoria);

-- =====================================================
-- LOTES
-- =====================================================
CREATE TABLE lotes (
    id_lote SERIAL PRIMARY KEY,
    id_producto INTEGER NOT NULL,
    fecha_ingreso TIMESTAMP,
    fecha_vencimiento TIMESTAMP,
    cantidad_inicial INTEGER NOT NULL,
    stock_actual INTEGER NOT NULL,
    estado estado_lote_enum,
    CONSTRAINT fk_lote_producto FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
);
CREATE INDEX idx_lotes_producto ON lotes(id_producto);
CREATE INDEX idx_lotes_vencimiento ON lotes(fecha_vencimiento);

-- =====================================================
-- PROMOCIONES
-- =====================================================
CREATE TABLE promociones (
    id_promocion SERIAL PRIMARY KEY,
    nombre VARCHAR(150),
    porcentaje_descuento DECIMAL(5,2),
    costo_puntos INTEGER NOT NULL DEFAULT 0,
    fecha_inicio TIMESTAMP,
    fecha_fin TIMESTAMP,
    estado BOOLEAN NOT NULL DEFAULT TRUE
);

-- =====================================================
-- VENTAS
-- =====================================================
CREATE TABLE ventas (
    id_venta SERIAL PRIMARY KEY,
    id_cliente INTEGER,
    id_usuario_cajero INTEGER NOT NULL,
    id_promocion INTEGER,
    tipo_entrega tipo_entrega_enum,
    estado estado_venta_enum,
    estado_pago estado_pago_enum,
    subtotal_productos DECIMAL(10,2) NOT NULL DEFAULT 0,
    costo_envio DECIMAL(10,2) NOT NULL DEFAULT 0,
    total_igv DECIMAL(10,2) NOT NULL DEFAULT 0,
    total DECIMAL(10,2) NOT NULL,
    direccion_envio VARCHAR(255),
    referencia_envio VARCHAR(255),
    puntos_ganados INTEGER NOT NULL DEFAULT 0,
    puntos_utilizados INTEGER NOT NULL DEFAULT 0,
    fecha_venta TIMESTAMP NOT NULL,
    CONSTRAINT fk_venta_cliente FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente),
    CONSTRAINT fk_venta_usuario FOREIGN KEY (id_usuario_cajero) REFERENCES usuarios(id_usuario),
    CONSTRAINT fk_venta_promocion FOREIGN KEY (id_promocion) REFERENCES promociones(id_promocion)
);
CREATE INDEX idx_ventas_cliente ON ventas(id_cliente);
CREATE INDEX idx_ventas_usuario ON ventas(id_usuario_cajero);
CREATE INDEX idx_ventas_promocion ON ventas(id_promocion);
CREATE INDEX idx_ventas_estado ON ventas(estado);

-- =====================================================
-- HISTORIAL DE ESTADOS DE VENTA
-- =====================================================
CREATE TABLE historial_estados_venta (
    id_historial SERIAL PRIMARY KEY,
    id_venta INTEGER NOT NULL,
    estado estado_venta_enum NOT NULL,
    fecha_cambio TIMESTAMP NOT NULL,
    id_usuario INTEGER NOT NULL,
    CONSTRAINT fk_historial_venta FOREIGN KEY (id_venta) REFERENCES ventas(id_venta),
    CONSTRAINT fk_historial_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);
CREATE INDEX idx_historial_venta ON historial_estados_venta(id_venta);

-- =====================================================
-- DETALLES DE VENTA
-- =====================================================
CREATE TABLE detalles_venta (
    id_detalle SERIAL PRIMARY KEY,
    id_venta INTEGER NOT NULL,
    id_producto INTEGER NOT NULL,
    tipo_detalle tipo_detalle_enum,
    cantidad INTEGER NOT NULL,
    precio_unitario DECIMAL(10,2) NOT NULL,
    subtotal DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_detalle_venta FOREIGN KEY (id_venta) REFERENCES ventas(id_venta),
    CONSTRAINT fk_detalle_producto FOREIGN KEY (id_producto) REFERENCES productos(id_producto)
);
CREATE INDEX idx_detalle_venta ON detalles_venta(id_venta);
CREATE INDEX idx_detalle_producto ON detalles_venta(id_producto);

-- =====================================================
-- MÉTODOS DE PAGO
-- =====================================================
CREATE TABLE metodos_pago (
    id_pago SERIAL PRIMARY KEY,
    id_venta INTEGER NOT NULL,
    tipo_pago tipo_pago_enum,
    monto DECIMAL(10,2) NOT NULL,
    numero_operacion VARCHAR(100),
    CONSTRAINT fk_pago_venta FOREIGN KEY (id_venta) REFERENCES ventas(id_venta)
);
CREATE INDEX idx_pago_venta ON metodos_pago(id_venta);

-- =====================================================
-- DOCUMENTOS
-- =====================================================
CREATE TABLE documentos (
    id_documento SERIAL PRIMARY KEY,
    id_venta INTEGER NOT NULL UNIQUE,
    tipo_documento tipo_documento_fiscal_enum,
    numero_serie VARCHAR(20) NOT NULL,
    numero_correlativo VARCHAR(20) NOT NULL,
    receptor_numero VARCHAR(20) NOT NULL,
    receptor_nombre VARCHAR(255) NOT NULL,
    receptor_direccion VARCHAR(255),
    url_archivo VARCHAR(500),
    fecha_generacion TIMESTAMP NOT NULL,
    CONSTRAINT fk_documento_venta FOREIGN KEY (id_venta) REFERENCES ventas(id_venta),
    CONSTRAINT uq_documento_serie_correlativo UNIQUE (numero_serie, numero_correlativo)
);
CREATE INDEX idx_documento_venta ON documentos(id_venta);

-- =====================================================
-- KARDEX INVENTARIO
-- =====================================================
CREATE TABLE kardex_inventario (
    id_movimiento SERIAL PRIMARY KEY,
    id_producto INTEGER NOT NULL,
    id_lote INTEGER,
    id_detalle INTEGER,
    id_usuario INTEGER NOT NULL,
    tipo_movimiento tipo_movimiento_kardex_enum NOT NULL,
    cantidad INTEGER NOT NULL,
    justificacion TEXT,
    fecha_movimiento TIMESTAMP NOT NULL,
    CONSTRAINT fk_kardex_producto FOREIGN KEY (id_producto) REFERENCES productos(id_producto),
    CONSTRAINT fk_kardex_lote FOREIGN KEY (id_lote) REFERENCES lotes(id_lote),
    CONSTRAINT fk_kardex_detalle FOREIGN KEY (id_detalle) REFERENCES detalles_venta(id_detalle),
    CONSTRAINT fk_kardex_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);
CREATE INDEX idx_kardex_producto ON kardex_inventario(id_producto);
CREATE INDEX idx_kardex_lote ON kardex_inventario(id_lote);
CREATE INDEX idx_kardex_detalle ON kardex_inventario(id_detalle);

-- =====================================================
-- CAJAS
-- =====================================================
CREATE TABLE cajas (
    id_caja SERIAL PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    estado BOOLEAN NOT NULL DEFAULT TRUE
);

-- =====================================================
-- TURNOS DE CAJA
-- =====================================================
CREATE TABLE turnos_caja (
    id_turno SERIAL PRIMARY KEY,
    id_caja INTEGER NOT NULL,
    id_usuario INTEGER NOT NULL,
    fecha_apertura TIMESTAMP,
    fecha_cierre TIMESTAMP,
    saldo_inicial DECIMAL(10,2),
    saldo_final_real DECIMAL(10,2),
    estado estado_turno_enum NOT NULL,
    CONSTRAINT fk_turno_caja FOREIGN KEY (id_caja) REFERENCES cajas(id_caja),
    CONSTRAINT fk_turno_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);
CREATE INDEX idx_turno_usuario ON turnos_caja(id_usuario);
CREATE INDEX idx_turno_caja ON turnos_caja(id_caja);

-- =====================================================
-- MOVIMIENTOS DE CAJA
-- =====================================================
CREATE TABLE movimientos_caja (
    id_movimiento_caja SERIAL PRIMARY KEY,
    id_turno INTEGER NOT NULL,
    tipo tipo_movimiento_caja_enum NOT NULL,
    monto DECIMAL(10,2) NOT NULL,
    descripcion TEXT,
    CONSTRAINT fk_movimiento_turno FOREIGN KEY (id_turno) REFERENCES turnos_caja(id_turno)
);
CREATE INDEX idx_movimiento_turno ON movimientos_caja(id_turno);

-- =====================================================
-- LOGS DEL SISTEMA
-- =====================================================
CREATE TABLE logs_sistema (
    id_log SERIAL PRIMARY KEY,
    id_usuario INTEGER,
    modulo VARCHAR(100) NOT NULL,
    accion VARCHAR(150) NOT NULL,
    detalle TEXT,
    ip_origen VARCHAR(45),
    fecha TIMESTAMP NOT NULL,
    CONSTRAINT fk_log_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);
CREATE INDEX idx_logs_usuario ON logs_sistema(id_usuario);
CREATE INDEX idx_logs_modulo ON logs_sistema(modulo);
CREATE INDEX idx_logs_fecha ON logs_sistema(fecha);

-- =====================================================
-- CONFIGURACIÓN DE RECOMPENSAS
-- =====================================================
CREATE TABLE configuracion_recompensas (
    id_config SERIAL PRIMARY KEY,
    tasa_conversion DECIMAL(10,2) NOT NULL,
    limite_puntos_billetera INTEGER NOT NULL,
    dias_expiracion INTEGER NOT NULL,
    estado BOOLEAN NOT NULL DEFAULT TRUE
);

-- =====================================================
-- MOVIMIENTOS DE PUNTOS
-- =====================================================
CREATE TABLE movimientos_puntos (
    id_movimiento_punto SERIAL PRIMARY KEY,
    id_cliente INTEGER NOT NULL,
    id_usuario INTEGER,
    id_venta INTEGER,
    id_detalle INTEGER,
    id_config INTEGER,
    tipo_movimiento tipo_movimiento_puntos_enum NOT NULL,
    cantidad INTEGER NOT NULL,
    saldo_puntos_resultante INTEGER NOT NULL,
    fecha_movimiento TIMESTAMP NOT NULL,
    fecha_expiracion TIMESTAMP,
    justificacion TEXT,
    CONSTRAINT fk_punto_cliente FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente),
    CONSTRAINT fk_punto_usuario FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario),
    CONSTRAINT fk_punto_venta FOREIGN KEY (id_venta) REFERENCES ventas(id_venta),
    CONSTRAINT fk_punto_detalle FOREIGN KEY (id_detalle) REFERENCES detalles_venta(id_detalle),
    CONSTRAINT fk_punto_config FOREIGN KEY (id_config) REFERENCES configuracion_recompensas(id_config)
);
CREATE INDEX idx_puntos_cliente ON movimientos_puntos(id_cliente);
CREATE INDEX idx_puntos_venta ON movimientos_puntos(id_venta);
CREATE INDEX idx_puntos_detalle ON movimientos_puntos(id_detalle);
CREATE INDEX idx_puntos_config ON movimientos_puntos(id_config);