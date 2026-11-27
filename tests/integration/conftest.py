"""Integration fixtures: a real Postgres + pgvector in Docker, migrated with Alembic.

The container starts once per test session. Each test runs inside a transaction that is rolled
back afterwards, so tests never see each other's rows, even when the code under test commits.
"""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session
from testcontainers.community.postgres import PostgresContainer

from app.db.session import get_db
from app.main import create_app
from app.services.storage import LocalStorage, get_storage

# Same image as docker-compose.yml and CI.
POSTGRES_IMAGE = "pgvector/pgvector:0.8.0-pg17"
ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    with PostgresContainer(POSTGRES_IMAGE, driver="psycopg") as postgres:
        url = postgres.get_connection_url()

        config = Config(str(ALEMBIC_INI))
        config.set_main_option("sqlalchemy.url", url)
        config.attributes["configure_logger"] = False  # keep the app's logging (see env.py)
        command.upgrade(config, "head")

        engine = create_engine(url)
        yield engine
        engine.dispose()


@pytest.fixture
def db(engine: Engine) -> Iterator[Session]:
    with engine.connect() as connection:
        transaction = connection.begin()
        # "create_savepoint": a commit() in app code only releases a savepoint, so the outer
        # transaction can still roll everything back at the end of the test.
        session = Session(bind=connection, join_transaction_mode="create_savepoint")
        try:
            yield session
        finally:
            session.close()
            transaction.rollback()


@pytest.fixture
def storage(tmp_path: Path) -> LocalStorage:
    """Uploads go to a per-test temporary folder, never to var/uploads."""
    return LocalStorage(tmp_path / "uploads")


@pytest.fixture
def client(db: Session, storage: LocalStorage) -> TestClient:
    app = create_app()

    def override_get_db() -> Iterator[Session]:
        yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_storage] = lambda: storage
    return TestClient(app)
