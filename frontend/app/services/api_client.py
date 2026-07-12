from typing import Optional
import httpx
from app.config import API_BASE_URL


class APIClient:
    def __init__(self):
        self._base_url = API_BASE_URL
        self._token: Optional[str] = None
        self._client: Optional[httpx.AsyncClient] = None
        self.on_unauthorized = None

    @property
    def token(self) -> Optional[str]:
        return self._token

    @token.setter
    def token(self, value: Optional[str]):
        changed = self._token != value
        self._token = value
        if changed:
            self._reset_client()

    def _reset_client(self):
        self._client = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = {}
            if self._token:
                headers["Authorization"] = f"Bearer {self._token}"
            self._client = httpx.AsyncClient(
                base_url=self._base_url, headers=headers, timeout=30.0, follow_redirects=True
            )
        return self._client

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    async def _handle_response(self, response: httpx.Response) -> dict:
        if response.status_code == 401:
            self.token = None
            if self.on_unauthorized:
                self.on_unauthorized()
        if response.status_code >= 400:
            detail = "Error del servidor"
            try:
                body = response.json()
                detail = body.get("detail", detail)
            except Exception:
                pass
            raise APIError(detail, response.status_code)
        return response.json()

    async def _request(self, method: str, path: str, **kwargs) -> dict:
        import asyncio
        client = await self._get_client()
        max_retries = 2
        for attempt in range(max_retries):
            try:
                if method == "GET":
                    response = await client.get(path, **kwargs)
                elif method == "POST":
                    response = await client.post(path, **kwargs)
                elif method == "PUT":
                    response = await client.put(path, **kwargs)
                elif method == "DELETE":
                    response = await client.delete(path, **kwargs)
                else:
                    raise ValueError(f"Método HTTP no soportado: {method}")
                
                return await self._handle_response(response)
            except (httpx.RequestError, APIError) as ex:
                is_retryable = isinstance(ex, httpx.RequestError) or (isinstance(ex, APIError) and ex.status_code >= 500)
                if not is_retryable or attempt == max_retries - 1:
                    raise ex
                # Pequeña pausa antes de reintentar (útil para cold starts de base de datos)
                await asyncio.sleep(2.5)

    async def get(self, path: str, **kwargs):
        return await self._request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs):
        return await self._request("POST", path, **kwargs)

    async def put(self, path: str, **kwargs):
        return await self._request("PUT", path, **kwargs)

    async def delete(self, path: str, **kwargs):
        return await self._request("DELETE", path, **kwargs)

    async def login(self, email: str, password: str) -> dict:
        data = await self.post(
            "/auth/login", json={"email": email, "password": password}
        )
        self.token = data["access_token"]
        return data

    async def me(self) -> dict:
        return await self.get("/auth/me")

    def logout(self):
        self.token = None


class APIError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


api_client = APIClient()
