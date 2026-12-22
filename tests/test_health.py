from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

from app.api import health
from app.main import app


@pytest.mark.parametrize(
    "connected, code, db_status",
    [(True, 200, "connected"), (False, 503, "disconnected")],
)
async def test_health(monkeypatch, connected, code, db_status):
    check = AsyncMock(return_value=connected)
    monkeypatch.setattr(health, "check_database", check)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health")

    check.assert_awaited_once()
    assert response.status_code == code
    assert response.json()["db"]["status"] == db_status
