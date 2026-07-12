# Fase 4 — Ventas POS

**Estado:** Completado
**Depende de:** Fase 0, Fase 1, Fase 2, Fase 3

## Objetivo

Implementar el modulo de ventas POS con transaccion atomica completa: creacion de venta, descuento de stock, registro en kardex, acumulacion de puntos, generacion de comprobante y registro de pago.

## Reglas de negocio

- Venta completa es una transaccion atomica (all-or-nothing)
- No se puede vender sin turno de caja abierto
- Boleta + DNI acumula puntos; Factura + RUC no acumula
- Cada venta descuenta stock y registra kardex automaticamente
- Lotes se descuentan por orden FEFO (First Expired First Out)

## Endpoints

### Ventas

| Metodo | Ruta | Descripcion | Rol |
|---|---|---|---|
| `POST` | `/ventas` | Crear venta (transaccion atomica) | `admin`, `cajero` |
| `GET` | `/ventas` | Listar ventas (filtros: fecha, estado, cajero) | `admin`, `cajero` |
| `GET` | `/ventas/{id}` | Obtener venta con detalle completo | `admin`, `cajero` |
| `PUT` | `/ventas/{id}/anular` | Anular venta (justificacion requerida) | `admin` |

### `POST /ventas` — Request

```json
{
  "id_cliente": 1,
  "tipo_entrega": "TIENDA",
  "detalles": [
    {
      "id_producto": 5,
      "cantidad": 2,
      "precio_unitario": 15.00
    }
  ],
  "metodos_pago": [
    {
      "tipo_pago": "EFECTIVO",
      "monto": 20.00
    },
    {
      "tipo_pago": "YAPE",
      "monto": 10.00
    }
  ],
  "tipo_documento": "BOLETA",
  "usar_puntos": 0
}
```

### `POST /ventas` — Que sucede atomicamente

1. Valida stock disponible
2. Valida turno de caja abierto para el cajero
3. Crea registro en `ventas`
4. Crea registros en `detalles_venta`
5. Crea registros en `metodos_pago`
6. Descuenta stock en `productos`
7. Descuenta lotes por FEFO (First Expired First Out)
8. Crea registros en `kardex_inventario`
9. Si es BOLETA + DNI: calcula y acumula puntos en `clientes` + `movimientos_puntos`
10. Genera `documento` (boleta/factura) con correlativo
11. Registra en `historial_estados_venta`
12. Registra en `movimientos_caja` (ingreso)
13. Si algo falla → rollback total

### Documentos (comprobantes)

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/documentos/{id}` | Obtener comprobante |
| `GET` | `/documentos/venta/{id_venta}` | Obtener comprobante de una venta |

### Metodos de pago

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/ventas/{id}/pagos` | Listar pagos de una venta |

### Kardex

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/kardex` | Listar movimientos (filtros: producto, tipo, fecha) |
| `GET` | `/kardex/producto/{id}` | Historial de movimientos de un producto |

## Archivos a crear/modificar

| Archivo | Contenido |
|---|---|
| `backend/app/schemas/ventas.py` | VentaCreate, VentaResponse, DetalleVentaCreate, etc. |
| `backend/app/schemas/pagos.py` | MetodoPagoCreate, MetodoPagoResponse |
| `backend/app/schemas/documentos.py` | DocumentoResponse |
| `backend/app/schemas/kardex.py` | KardexResponse |
| `backend/app/services/venta_service.py` | Logica de transaccion atomica |
| `backend/app/services/kardex_service.py` | Registro y consulta de kardex |
| `backend/app/services/documento_service.py` | Generacion de correlativos |
| `backend/app/api/v1/ventas.py` | Router ventas |
| `backend/app/api/v1/kardex.py` | Router kardex |
