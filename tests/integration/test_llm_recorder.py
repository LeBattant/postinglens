import logging
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import LLMCall, LLMCallPurpose, LLMCallStatus
from app.llm.recorder import CallRecord, DbCallRecorder
from app.llm.types import CallMeta, Usage
from app.services.api_keys import create_user_with_key


@pytest.fixture
def recorder(db: Session) -> DbCallRecorder:
    # In production the recorder opens its own session on the engine (its own transaction).
    # Here it joins the test's connection through savepoints, so the test can still roll back.
    connection = db.connection()
    return DbCallRecorder(sessionmaker(bind=connection, join_transaction_mode="create_savepoint"))


def _record(user_id: uuid.UUID | None, **overrides: object) -> CallRecord:
    fields: dict[str, object] = {
        "meta": CallMeta(LLMCallPurpose.EXTRACT, "extract_v1", user_id),
        "model": "gpt-5-mini-2025-08-07",
        "status": LLMCallStatus.OK,
        "usage": Usage(input_tokens=1200, output_tokens=300),
        "latency_ms": 2345,
        "cost_usd": Decimal("0.000900"),
        "request_id": "req-1",
    }
    fields.update(overrides)
    return CallRecord(**fields)  # type: ignore[arg-type]


def test_record_is_written_with_every_field(db: Session, recorder: DbCallRecorder) -> None:
    user, _ = create_user_with_key(db, name="Ada")

    recorder.record(_record(user.id))

    row = db.scalars(select(LLMCall)).one()
    assert (row.user_id, row.request_id) == (user.id, "req-1")
    assert (row.purpose, row.status) == (LLMCallPurpose.EXTRACT, LLMCallStatus.OK)
    assert (row.model, row.prompt_version) == ("gpt-5-mini-2025-08-07", "extract_v1")
    assert (row.input_tokens, row.output_tokens, row.latency_ms) == (1200, 300, 2345)
    assert row.cost_usd == Decimal("0.000900")
    assert row.error is None


def test_failed_attempts_are_recorded_too(db: Session, recorder: DbCallRecorder) -> None:
    recorder.record(
        _record(None, status=LLMCallStatus.ERROR, usage=Usage(), error="RateLimitError (429): x")
    )

    row = db.scalars(select(LLMCall)).one()
    assert row.status == LLMCallStatus.ERROR
    assert row.error == "RateLimitError (429): x"
    assert row.user_id is None  # calls outside a request (eval runs) have no user


def test_a_failing_write_is_logged_not_raised(
    db: Session, recorder: DbCallRecorder, caplog: pytest.LogCaptureFixture
) -> None:
    # A user id that does not exist violates the foreign key.
    with caplog.at_level(logging.ERROR):
        recorder.record(_record(uuid.uuid4()))

    assert "could not record llm call" in caplog.text
    assert db.scalars(select(LLMCall)).all() == []
