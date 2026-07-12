# Fase 3 — Integracion Consulta DNI/RUC

**Estado:** Completada
**Depende de:** Fase 0, Fase 1, Fase 2 (clientes)

## Objetivo

Crear el servicio `consulta_peru_service.py` que consuma la **API externa
[json.pe](https://docs.json.pe/)** para validar y autocompletar datos de clientes
por DNI y RUC.

> [!NOTE]
> Originalmente esta fase integraba un microservicio local `consulta-peru`
> (Flask, puerto 5000). Ese microservicio fue **eliminado** y reemplazado por la
> API externa json.pe, que es mas estable (uptime 99.9%), no requiere
> mantenimiento local y simplifica el despliegue (un servicio menos en Docker).

## API externa json.pe

Documentacion oficial: https://docs.json.pe/

Autenticacion mediante **Bearer token** (header `Authorization: Bearer <token>`).
El token se configura en la variable de entorno `JSONPE_API_TOKEN`.

### Endpoints utilizados

| Endpoint | Metodo | Body | Uso |
|---|---|---|---|
| `https://api.json.pe/api/dni` | `POST` | `{"dni": "27427864"}` | Consultar persona natural por DNI |
| `https://api.json.pe/api/ruc` | `POST` | `{"ruc": "20552103816"}` | Consultar empresa por RUC |

### Respuesta DNI (200)

```json
{
  "success": true,
  "message": "exito",
  "data": {
    "numero": "27427864",
    "nombre_completo": "CASTILLO TERRONES, JOSE PEDRO",
    "nombres": "JOSE PEDRO",
    "apellido_paterno": "CASTILLO",
    "apellido_materno": "TERRONES",
    "codigo_verificacion": 7,
    "direccion": "",
    "direccion_completa": "",
    "ubigeo_reniec": "",
    "ubigeo_sunat": "",
    "ubigeo": [null, null, null]
  }
}
```

### Respuesta RUC (200)

```json
{
  "success": true,
  "message": "exito",
  "data": {
    "ruc": "20552103816",
    "nombre_o_razon_social": "AGROLIGHT PERU S.A.C.",
    "estado": "SUSPENSION TEMPORAL",
    "condicion": "HABIDO",
    "departamento": "LIMA",
    "provincia": "LIMA",
    "distrito": "SANTA ANITA",
    "direccion": "PJ. JORGE BASADRE NRO. 158 ...",
    "direccion_completa": "PJ. JORGE BASADRE NRO. 158 ..., LIMA - LIMA - SANTA ANITA",
    "ubigeo_sunat": "150137",
    "ubigeo": ["15", "1501", "150137"]
  }
}
```

## Que se construyo

### Servicio

`backend/app/services/consulta_peru_service.py`

```python
# Funciones implementadas:

async def consultar_dni(dni: str) -> dict | None
    # POST https://api.json.pe/api/dni  con body {"dni": dni}
    # Requiere header Authorization: Bearer <JSONPE_API_TOKEN>
    # Mapea data -> {dni, nombres, apellido_paterno, apellido_materno, direccion}

async def consultar_ruc(ruc: str) -> dict | None
    # POST https://api.json.pe/api/ruc  con body {"ruc": ruc}
    # Requiere header Authorization: Bearer <JSONPE_API_TOKEN>
    # Mapea data -> {ruc, razon_social, direccion, estado}
```

Ambas funciones:
- Usan `httpx.AsyncClient` con timeout de 10s.
- Toman la URL base y el token desde `get_settings()`.
- Retornan `None` ante error de red o respuesta `success: false`.

### Configuracion

En `.env`:

```env
JSONPE_API_URL=https://api.json.pe/api
JSONPE_API_TOKEN=<tu_token_de_json_pe>
```

Definidas en `backend/app/core/config.py` como `Settings.JSONPE_API_URL` y
`Settings.JSONPE_API_TOKEN`.

### Endpoints del backend

| Metodo | Ruta | Descripcion |
|---|---|---|
| `GET` | `/clientes/consultar-dni/{dni}` | Consulta DNI: primero en BD, luego en json.pe |
| `GET` | `/clientes/consultar-ruc/{ruc}` | Consulta RUC: primero en BD, luego en json.pe |

La respuesta usa los mismos schemas `ConsultaDNIResponse` / `ConsultaRUCResponse`
de siempre, por lo que el **frontend no requiere cambios**.

### Flujo en el POS

1. Cajero ingresa DNI en el POS
2. Frontend llama a `GET /clientes/consultar-dni/{dni}`
3. Backend busca primero en la base de datos local
4. Si el cliente existe, retorna sus datos (`fuente: "bd"`)
5. Si no existe, consulta `POST https://api.json.pe/api/dni` (`fuente: "reniec"`)
6. El frontend autocompleta el formulario con los datos recibidos
7. Al confirmar, se crea el cliente con `POST /clientes`

## Archivos modificados

| Archivo | Cambio |
|---|---|
| `backend/app/services/consulta_peru_service.py` | Reescrito: cliente HTTP de la API json.pe |
| `backend/app/core/config.py` | Nuevas settings `JSONPE_API_URL`, `JSONPE_API_TOKEN` |
| `.env` / `.env.example` | Variables `JSONPE_API_URL` / `JSONPE_API_TOKEN` |

> Los endpoints de `backend/app/api/v1/clientes.py` y los schemas de
> `backend/app/schemas/clientes.py` **no cambiaron**: el contrato hacia el
> frontend se mantiene identico.

## Eliminacion del microservicio local

Como parte de esta integracion se elimino:

- La carpeta `consulta-peru/` (Dockerfile, `app.py`, etc.).
- El servicio `consulta-peru` del `docker-compose.yml`.
- Las variables `CONSULTA_PERU_API_URL` / `CONSULTA_PERU_API_TOKEN`.
- La espera de salud del servicio en `scripts/setup.py`.

El backend ya no depende de ningun servicio local para DNI/RUC, solo de
connectividad a internet y un token valido de json.pe.
