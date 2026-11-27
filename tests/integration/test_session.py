"""The real engine, session factory and get_db, pointed at the test container.

Every other API test replaces get_db with a per-test transaction. These tests use the production
code path unchanged, so a mistake in app/db/session.py cannot hide behind the test fixtures.
"""

import time
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from app.core.config import Settings
from app.db import session as db_session
from app.main import create_app


def _use_database(monkeypatch: pytest.MonkeyPatch, url: str) -> None:
    settings = Settings(_env_file=None, database_url=url)  # type: ignore[call-arg]
    monkeypatch.setattr(db_session, "get_settings", lambda: settings)


@pytest.fixture(autouse=True)
def fresh_engine_cache() -> Iterator[None]:
    """Each test builds its own engine; afterwards it is disposed and the cache cleared, even if
    the test failed, so no other test inherits an engine pointing at the wrong database."""
    db_session.get_engine.cache_clear()
    db_session.get_sessionmaker.cache_clear()
    yield
    db_session.get_engine().dispose()
    db_session.get_engine.cache_clear()
    db_session.get_sessionmaker.cache_clear()


@pytest.fixture
def real_database(engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    _use_database(monkeypatch, engine.url.render_as_string(hide_password=False))


@pytest.mark.usefixtures("real_database")
def test_get_db_yields_a_working_session_and_closes_it() -> None:
    dependency = db_session.get_db()
    session = next(dependency)

    assert session.execute(text("SELECT 1")).scalar() == 1
    assert session.in_transaction()

    with pytest.raises(StopIteration):
        next(dependency)  # what FastAPI does after the response
    assert not session.in_transaction()  # closed: the connection went back to the pool


@pytest.mark.usefixtures("real_database")
def test_engine_settings() -> None:
    engine = db_session.get_engine()

    assert engine.pool._pre_ping is True  # type: ignore[attr-defined]
    assert engine.dialect.driver == "psycopg"
    assert db_session.get_engine() is engine  # one engine (and pool) per process


@pytest.mark.usefixtures("real_database")
def test_ready_is_200_against_the_real_database() -> None:
    client = TestClient(create_app())  # no dependency overrides

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"database": "ok"}}


def test_ready_is_503_quickly_when_the_database_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Port 1 on localhost: nothing listens there, so the connection is refused at once.
    _use_database(monkeypatch, "postgresql+psycopg://u:p@127.0.0.1:1/nothing")
    client = TestClient(create_app())

    start = time.perf_counter()
    response = client.get("/ready")
    elapsed = time.perf_counter() - start

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "checks": {"database": "error"}}
    assert elapsed < 6  # bounded by connect_timeout=5, not the OS default of minutes
