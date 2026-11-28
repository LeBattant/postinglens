"""Token-bucket rate limiting per API key, against real Postgres."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, delete, select, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core import rate_limit
from app.core.config import Settings, get_settings
from app.core.errors import PROBLEM_CONTENT_TYPE
from app.core.security import hash_api_key
from app.db.models import ApiKey, User
from app.llm.client import get_llm_client
from app.services.api_keys import create_user_with_key
from app.services.postings import create_text_posting
from tests.fakes import FakeLLMClient, answer

CAPACITY = 3
LLM_COST = 3


def limits(client: TestClient, **overrides: Any) -> None:
    settings = Settings(
        _env_file=None,  # type: ignore[call-arg]
        rate_limit_capacity=CAPACITY,
        rate_limit_refill_per_minute=60,  # one token per second
        rate_limit_llm_cost=LLM_COST,
        **overrides,
    )
    client.app.dependency_overrides[get_settings] = lambda: settings  # type: ignore[attr-defined]


@pytest.fixture
def ada(db: Session) -> tuple[User, dict[str, str]]:
    user, key = create_user_with_key(db, name="Ada")
    return user, {"X-API-Key": key}


def _key(db: Session, headers: dict[str, str]) -> ApiKey:
    return db.scalars(
        select(ApiKey).where(ApiKey.key_hash == hash_api_key(headers["X-API-Key"]))
    ).one()


def _set_bucket(
    db: Session, headers: dict[str, str], tokens: float, seconds_ago: float = 0
) -> None:
    db.execute(
        update(ApiKey)
        .where(ApiKey.id == _key(db, headers).id)
        .values(
            rate_tokens=tokens, rate_updated_at=datetime.now(UTC) - timedelta(seconds=seconds_ago)
        )
    )
    db.commit()


def _statuses(client: TestClient, headers: dict[str, str], n: int) -> list[int]:
    return [client.get("/me", headers=headers).status_code for _ in range(n)]


def test_a_burst_up_to_capacity_then_429(
    client: TestClient, ada: tuple[User, dict[str, str]]
) -> None:
    limits(client)

    assert _statuses(client, ada[1], CAPACITY) == [200] * CAPACITY
    refused = client.get("/me", headers=ada[1])

    assert refused.status_code == 429
    assert refused.headers["content-type"] == PROBLEM_CONTENT_TYPE
    assert refused.headers["retry-after"] == "1"  # one token per second
    assert refused.json()["detail"] == "Rate limit exceeded for this API key. Try again in 1 s."


def test_each_key_has_its_own_bucket(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    limits(client)
    _, bob_key = create_user_with_key(db, name="Bob")
    _statuses(client, ada[1], CAPACITY + 1)

    assert _statuses(client, {"X-API-Key": bob_key}, CAPACITY) == [200] * CAPACITY


def test_the_bucket_refills_over_time(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    limits(client)
    _set_bucket(db, ada[1], tokens=0, seconds_ago=2)  # empty two seconds ago: 2 tokens now

    assert _statuses(client, ada[1], 3) == [200, 200, 429]


def test_the_bucket_never_holds_more_than_its_capacity(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    limits(client)
    _set_bucket(db, ada[1], tokens=0, seconds_ago=86_400)  # a day idle

    assert _statuses(client, ada[1], CAPACITY + 1) == [200] * CAPACITY + [429]


def test_an_llm_request_costs_more(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    limits(client)
    posting = create_text_posting(db, ada[0], "Backend Engineer. Python required.")
    client.app.dependency_overrides[get_llm_client] = lambda: FakeLLMClient(  # type: ignore[attr-defined]
        [answer({
            "title": "Backend Engineer", "company": None, "location": None, "work_mode": None,
            "seniority": None, "required_skills": ["Python"], "nice_to_have_skills": [],
            "years_of_experience": {"min": None, "max": None}, "education": None,
            "languages": [], "deadline": None,
        })]
    )  # fmt: skip

    extracted = client.post(f"/postings/{posting.id}/extractions", headers=ada[1])

    assert extracted.status_code == 201
    assert _key(db, ada[1]).rate_tokens == pytest.approx(0, abs=0.1)  # 3 tokens for 1 request
    assert client.get("/me", headers=ada[1]).status_code == 429


def test_a_refused_llm_request_never_reaches_the_model(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    limits(client)
    posting = create_text_posting(db, ada[0], "Backend Engineer.")
    llm = FakeLLMClient()  # no script: any model call would fail the test
    client.app.dependency_overrides[get_llm_client] = lambda: llm  # type: ignore[attr-defined]
    _set_bucket(db, ada[1], tokens=2)  # enough for a read, not for an LLM request

    refused = client.post(f"/postings/{posting.id}/extractions", headers=ada[1])

    assert refused.status_code == 429
    assert llm.chat_requests == []
    assert 1 <= int(refused.headers["retry-after"]) <= LLM_COST


def test_rate_limiting_can_be_turned_off(
    client: TestClient, ada: tuple[User, dict[str, str]]
) -> None:
    limits(client, rate_limit_enabled=False)

    assert _statuses(client, ada[1], CAPACITY * 3) == [200] * (CAPACITY * 3)


def test_requests_without_a_valid_key_do_not_touch_any_bucket(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    limits(client)

    assert client.get("/me", headers={"X-API-Key": "pl_wrong"}).status_code == 401
    assert _key(db, ada[1]).rate_tokens is None  # still a full, untouched bucket


def test_settings_reject_an_llm_cost_larger_than_the_bucket() -> None:
    with pytest.raises(ValueError, match="cannot be larger than RATE_LIMIT_CAPACITY"):
        Settings(_env_file=None, rate_limit_capacity=5, rate_limit_llm_cost=6)  # type: ignore[call-arg]


def test_take_refuses_a_cost_that_can_never_fit(
    db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    with pytest.raises(ValueError, match="can never fit"):
        rate_limit.take(db, _key(db, ada[1]).id, cost=4, capacity=3, refill_per_minute=60)


def test_retry_after_is_the_time_to_refill_the_missing_tokens(
    db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    _set_bucket(db, ada[1], tokens=0.5)

    decision = rate_limit.take(db, _key(db, ada[1]).id, cost=3, capacity=3, refill_per_minute=30)

    assert decision.allowed is False
    assert decision.retry_after_seconds == 5  # 2.5 tokens missing at 0.5 tokens a second


# --- concurrency ---------------------------------------------------------------------------


@pytest.fixture
def committed_key(engine: Engine) -> Iterator[ApiKey]:
    """A key committed for real (outside the per-test transaction), so two connections see it."""
    with Session(engine, expire_on_commit=False) as session:
        user, _ = create_user_with_key(session, name="Concurrency")
        key = session.scalars(select(ApiKey).where(ApiKey.user_id == user.id)).one()
    yield key
    with Session(engine) as session:
        session.execute(delete(User).where(User.id == key.user_id))
        session.commit()


def test_concurrent_requests_on_one_key_are_serialized(
    engine: Engine, committed_key: ApiKey
) -> None:
    """The take holds a row lock until it commits, so two requests cannot both spend the same
    token. Shown with two connections: while the first holds the lock, the second waits (here it
    gives up after 200 ms instead)."""
    with Session(engine) as first, Session(engine) as second:
        first.execute(
            rate_limit._TAKE,
            {"key_id": committed_key.id, "cost": 1, "capacity": 1, "per_second": 1},
        )
        # first has not committed: it still holds the lock
        second.execute(text("SET LOCAL lock_timeout = '200ms'"))
        with pytest.raises(OperationalError, match="lock timeout"):
            rate_limit.take(second, committed_key.id, cost=1, capacity=1, refill_per_minute=60)
        second.rollback()
        first.commit()

        # Lock released: the second request now sees the bucket the first one left (empty).
        decision = rate_limit.take(
            second, committed_key.id, cost=1, capacity=1, refill_per_minute=60
        )
        assert decision.allowed is False
