import asyncio
import os
from unittest.mock import patch

import pytest
import httpx
from sqlalchemy.exc import OperationalError

# No live database or local credentials are needed for this suite.
with patch.dict(os.environ, DATABASE_URL="postgresql+psycopg2://localhost/test"):
    from app.main import app


async def request(path):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path)


def test_app_health():
    response = asyncio.run(request("/health"))
    assert response.status_code == 200
    assert response.json() == {"app": "HiiiFi Messenger", "status": "ok"}


@pytest.mark.parametrize("available", [True, False])
def test_database_health_and_cleanup(available):
    with patch("app.database.SessionLocal") as factory:
        session = factory.return_value.__enter__.return_value
        if available:
            session.scalar.return_value = 1
        else:
            session.scalar.side_effect = OperationalError(None, None, Exception("private detail"))

        response = asyncio.run(request("/health/db"))
        assert str(session.scalar.call_args.args[0]) == "SELECT 1"
        factory.return_value.__exit__.assert_called_once()
        if available:
            assert response.status_code == 200
            assert response.json() == {"status": "ok"}
        else:
            assert response.status_code == 503
            assert response.json() == {"detail": "Database unavailable"}
