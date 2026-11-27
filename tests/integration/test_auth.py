from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import PROBLEM_CONTENT_TYPE
from app.db.models import ApiKey
from app.services.api_keys import create_user_with_key


def _key_row(db: Session, plain: str) -> ApiKey:
    return db.scalars(select(ApiKey).where(ApiKey.key_prefix == plain[:9])).one()


def test_valid_key_returns_its_user(client: TestClient, db: Session) -> None:
    user, key = create_user_with_key(db, name="Ada")

    response = client.get("/me", headers={"X-API-Key": key})

    assert response.status_code == 200
    assert response.json() == {"id": str(user.id), "name": "Ada"}


def test_missing_key_is_401_problem(client: TestClient) -> None:
    response = client.get("/me")

    assert response.status_code == 401
    assert response.headers["content-type"] == PROBLEM_CONTENT_TYPE
    assert response.headers["www-authenticate"] == "ApiKey"
    assert response.json()["detail"] == "Missing API key. Send it in the X-API-Key header."


def test_unknown_key_is_401(client: TestClient) -> None:
    response = client.get("/me", headers={"X-API-Key": "pl_not-a-real-key"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key."


def test_revoked_key_is_401_with_the_same_message(client: TestClient, db: Session) -> None:
    _, key = create_user_with_key(db, name="Ada")
    _key_row(db, key).revoked_at = datetime.now(UTC)
    db.commit()

    response = client.get("/me", headers={"X-API-Key": key})

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid API key."


def test_each_key_authenticates_only_its_own_user(client: TestClient, db: Session) -> None:
    ada, ada_key = create_user_with_key(db, name="Ada")
    bob, bob_key = create_user_with_key(db, name="Bob")

    assert client.get("/me", headers={"X-API-Key": ada_key}).json()["id"] == str(ada.id)
    assert client.get("/me", headers={"X-API-Key": bob_key}).json()["id"] == str(bob.id)


def test_plain_key_is_never_stored(db: Session) -> None:
    _, key = create_user_with_key(db, name="Ada")

    row = _key_row(db, key)
    assert key not in (row.key_hash, row.key_prefix, row.name)
    assert len(row.key_hash) == 64


def test_last_used_at_is_set_then_throttled(client: TestClient, db: Session) -> None:
    _, key = create_user_with_key(db, name="Ada")
    row = _key_row(db, key)
    assert row.last_used_at is None

    client.get("/me", headers={"X-API-Key": key})
    db.refresh(row)
    first_use = row.last_used_at
    assert first_use is not None

    client.get("/me", headers={"X-API-Key": key})
    db.refresh(row)
    assert row.last_used_at == first_use  # within 5 minutes: not written again

    row.last_used_at = first_use - timedelta(minutes=10)
    db.commit()
    client.get("/me", headers={"X-API-Key": key})
    db.refresh(row)
    assert row.last_used_at is not None and row.last_used_at > first_use - timedelta(minutes=10)
