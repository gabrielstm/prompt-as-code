import pytest
from httpx import ASGITransport, AsyncClient

from src.api.app import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestHealthEndpoint:
    async def test_health(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestPromptsEndpoint:
    async def test_listar_prompts(self, client):
        response = await client.get("/api/v1/prompts/")
        assert response.status_code == 200
        data = response.json()
        assert "resumo_financeiro" in data
        assert "classificacao_ticket" in data
