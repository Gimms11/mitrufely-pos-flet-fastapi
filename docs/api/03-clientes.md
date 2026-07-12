# 03 — Clientes

**Base:** `/api/v1/clientes`
**Roles:** `admin`, `cajero` (lectura/creacion), `almacen` (solo lectura)

## `GET /`

Lista clientes con paginacion y busqueda.

**Query params:** `?q=garayar&pagina=1&limite=20`

**Response 200:**
```json
{
  "items": [
    {
      "id_cliente": 1,
      "tipo_documento": "DNI",
      "numero_documento": "72720455",
      "nombres": "ALBERT MIJAEL",
      "apellido_paterno": "GARAYAR",
      "apellido_materno": "MUNIVE",
      "fecha_nacimiento": "2000-10-16",
      "sexo": "M",
      "direccion": "Av. Principal 123",
      "email": "albert@email.com",
      "telefono": "999888777",
      "puntos_actuales": 150
    }
  ],
  "total": 1,
  "pagina": 1,
  "limite": 20
}
```

---

## `GET /{id}`

Obtiene un cliente por ID.

**Response 200:**
```json
{
  "id_cliente": 1,
  "tipo_documento": "DNI",
  "numero_documento": "72720455",
  "nombres": "ALBERT MIJAEL",
  "apellido_paterno": "GARAYAR",
  "apellido_materno": "MUNIVE",
  "fecha_nacimiento": "2000-10-16",
  "sexo": "M",
  "direccion": "Av. Principal 123",
  "email": "albert@email.com",
  "telefono": "999888777",
  "referencia": "Calle los Olivos",
  "puntos_actuales": 150
}
```

---

## `POST /`

Crea un cliente manualmente.

**Request:**
```json
{
  "tipo_documento": "DNI",
  "numero_documento": "72720455",
  "nombres": "ALBERT MIJAEL",
  "apellido_paterno": "GARAYAR",
  "apellido_materno": "MUNIVE",
  "fecha_nacimiento": "2000-10-16",
  "sexo": "M",
  "direccion": "Av. Principal 123",
  "email": "albert@email.com",
  "telefono": "999888777"
}
```

**Response 201:** (schema del cliente creado)

| Status | Detail |
|---|---|
| `400` | Numero de documento ya registrado |

---

## `PUT /{id}`

Actualiza datos de un cliente.

---

## `DELETE /{id}`

Elimina logicamente un cliente (soft delete: `is_deleted = true`). Las referencias historicas en ventas permanecen intactas.

**Response 200:**
```json
{
  "detail": "Cliente eliminado"
}
```

**Nota:** Los clientes eliminados no aparecen en busquedas del POS ni en `GET /clientes`, pero sus registros historicos de venta conservan el `id_cliente`.

---

## `GET /buscar/{documento}`

Busca un cliente por numero de documento.

**Response 200:** (mismo schema que `GET /{id}`)

| Status | Detail |
|---|---|
| `404` | Cliente con identificador '72720455' no encontrado |

---

## `GET /consultar-dni/{dni}`

Consulta un DNI: si el cliente ya existe en BD, retorna sus datos. Si no, consulta la API externa [json.pe](https://docs.json.pe/) (`POST https://api.json.pe/api/dni`) y retorna los datos para autocompletar.

**Response 200 (existe en BD):**
```json
{
  "fuente": "bd",
  "cliente": {
    "id_cliente": 1,
    "tipo_documento": "DNI",
    "numero_documento": "72720455",
    "nombres": "ALBERT MIJAEL",
    "apellido_paterno": "GARAYAR",
    "apellido_materno": "MUNIVE",
    "puntos_actuales": 150
  }
}
```

**Response 200 (no existe, datos de API):**
```json
{
  "fuente": "reniec",
  "cliente": {
    "tipo_documento": "DNI",
    "numero_documento": "27427864",
    "nombres": "JOSE PEDRO",
    "apellido_paterno": "CASTILLO",
    "apellido_materno": "TERRONES",
    "direccion": "Av. Principal 123"
  }
}
```

| Status | Detail |
|---|---|
| `200` (`fuente: "no_encontrado"`) | DNI no encontrado en BD ni en json.pe |

> La consulta externa requiere la variable `JSONPE_API_TOKEN` configurada en `.env`
> y conectividad a internet. json.pe no retorna `sexo`, `fecha_nacimiento` ni
> `telefono` (esos campos llegan como `null`).

---

## `GET /consultar-ruc/{ruc}`

Consulta un RUC: si el cliente ya existe en BD, retorna sus datos. Si no, consulta la API externa [json.pe](https://docs.json.pe/) (`POST https://api.json.pe/api/ruc`).

**Response 200:**
```json
{
  "fuente": "sunat",
  "empresa": {
    "ruc": "20552103816",
    "razon_social": "AGROLIGHT PERU S.A.C.",
    "direccion": "PJ. JORGE BASADRE NRO. 158 ..., LIMA - LIMA - SANTA ANITA",
    "estado": "SUSPENSION TEMPORAL"
  }
}
```
