from collections.abc import Iterator
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import create_app


def _client_with_db(session: MagicMock) -> TestClient:
    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_health_returns_ok() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_returns_ok_when_database_answers() -> None:
    session = MagicMock(spec=Session)

    response = _client_with_db(session).get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok"}}
    session.execute.assert_called_once()


def test_ready_returns_503_without_leaking_details(caplog: pytest.LogCaptureFixture) -> None:
    session = MagicMock(spec=Session)
    session.execute.side_effect = OperationalError(
        "SELECT 1", {}, Exception("connection to db.internal:5432 refused")
    )

    response = _client_with_db(session).get("/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "checks": {"database": "error"}}
    assert "db.internal" not in response.text
    assert "readiness check failed" in caplog.text
