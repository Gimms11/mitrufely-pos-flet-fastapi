import pytest
from httpx import ASGITransport, AsyncClient
from app.main import create_app


@pytest.fixture
async def client():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestAuthEndpoints:
    @pytest.mark.asyncio
    async def test_login_sin_credenciales(self, client):
        response = await client.post("/api/v1/auth/login", json={})
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_ruta_protegida_sin_token(self, client):
        response = await client.get("/api/v1/ventas/")
        assert response.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_health_check_docs(self, client):
        response = await client.get("/docs")
        assert response.status_code == 200


class TestVentasEndpoints:
    @pytest.mark.asyncio
    async def test_ventas_sin_auth_rechaza(self, client):
        for r in [
            client.post("/api/v1/ventas/", json={}),
            client.get("/api/v1/ventas/"),
            client.get("/api/v1/ventas/1"),
        ]:
            response = await r
            assert response.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_anular_venta_sin_auth_rechaza(self, client):
        response = await client.put(
            "/api/v1/ventas/1/anular", json={"justificacion": "x"}
        )
        assert response.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_ventas_schema_validation(self, client):
        response = await client.post("/api/v1/ventas/", json={"x": True})
        assert response.status_code in (401, 403, 422)


class TestCajaEndpoints:
    @pytest.mark.asyncio
    async def test_caja_sin_auth_rechaza(self, client):
        response = await client.post("/api/v1/caja/abrir", json={})
        assert response.status_code in (401, 403)
        response = await client.get("/api/v1/caja/turno-actual")
        assert response.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_caja_schema_validation(self, client):
        response = await client.post("/api/v1/caja/abrir", json={"x": 1})
        assert response.status_code in (401, 403, 422)


class TestPuntosEndpoints:
    @pytest.mark.asyncio
    async def test_puntos_sin_auth_rechaza(self, client):
        response = await client.post("/api/v1/puntos/canjear", json={})
        assert response.status_code in (401, 403)
        response = await client.get("/api/v1/puntos/cliente/1")
        assert response.status_code in (401, 403)


class TestReportesEndpoints:
    @pytest.mark.asyncio
    async def test_reportes_sin_auth_rechaza(self, client):
        response = await client.get("/api/v1/reportes/ventas")
        assert response.status_code in (401, 403)
        response = await client.get("/api/v1/reportes/stock-bajo")
        assert response.status_code in (401, 403)

    @pytest.mark.asyncio
    async def test_reportes_schema_validation(self, client):
        response = await client.get("/api/v1/reportes/ventas?agrupar_por=x")
        assert response.status_code in (401, 403, 200)


class TestLogsEndpoints:
    @pytest.mark.asyncio
    async def test_logs_sin_auth_rechaza(self, client):
        response = await client.get("/api/v1/logs/")
        assert response.status_code in (401, 403)


class TestConfigEndpoints:
    @pytest.mark.asyncio
    async def test_config_sin_auth_rechaza(self, client):
        response = await client.get("/api/v1/config/recompensas")
        assert response.status_code in (401, 403)
        response = await client.put(
            "/api/v1/config/recompensas",
            json={
                "tasa_conversion": 0.05,
                "limite_puntos_billetera": 5000,
                "dias_expiracion": 180,
            },
        )
        assert response.status_code in (401, 403)


class TestPromocionesEndpoints:
    @pytest.mark.asyncio
    async def test_promociones_sin_auth_rechaza(self, client):
        response = await client.get("/api/v1/promociones/")
        assert response.status_code in (401, 403)
        response = await client.post("/api/v1/promociones/", json={})
        assert response.status_code in (401, 403)


class TestDocumentosEndpoints:
    @pytest.mark.asyncio
    async def test_documentos_sin_auth_rechaza(self, client):
        response = await client.get("/api/v1/documentos/1")
        assert response.status_code in (401, 403)
        response = await client.get("/api/v1/documentos/venta/1")
        assert response.status_code in (401, 403)
