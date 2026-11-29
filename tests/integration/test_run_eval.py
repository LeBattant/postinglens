"""The eval end to end on Postgres: real extraction code, real alias normalization, a fake model.
The model answers what a perfect extractor would, except where a test says otherwise."""

from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import LLMCall, LLMCallPurpose, LLMCallStatus, SkillAlias, User
from eval.gold import GoldCase, load_gold
from eval.metrics import score_case
from eval.run_eval import EVAL_USER, call_totals, get_eval_user, make_extractor
from eval.runner import run_attempts
from tests.fakes import FakeLLMClient, answer

GOLD = {c.id: c for c in load_gold()}


def as_answer(case: GoldCase, **overrides: Any) -> dict[str, Any]:
    data = case.expected.model_dump(mode="json")
    data.update(overrides)
    return data


def sessions_on(db: Session) -> Any:
    """New sessions on the test's connection, so they see its rows and are rolled back with it."""
    connection = db.connection()
    return lambda: Session(bind=connection, join_transaction_mode="create_savepoint")


def test_a_perfect_model_scores_perfectly_after_alias_normalization(db: Session) -> None:
    db.add(SkillAlias(alias="postgres", canonical="PostgreSQL"))
    db.flush()
    case = GOLD["001"]
    assert "PostgreSQL" in case.expected.required_skills
    # The model writes the alias; normalization must turn it into the gold name.
    skills = ["Postgres" if s == "PostgreSQL" else s for s in case.expected.required_skills]
    llm = FakeLLMClient([answer(as_answer(case, required_skills=skills))])
    user_id = get_eval_user(db)

    [attempt] = run_attempts(
        [case], 1, make_extractor(sessions_on(db), llm, user_id, "extract_v2"), workers=1
    )

    assert attempt.got is not None and attempt.error is None
    assert score_case(case.expected, attempt.got).wrong_fields == []
    # The prompt version asked for is the one sent, and the posting is the gold text.
    request = llm.chat_requests[0]
    assert request.meta.prompt_version == "extract_v2"
    assert request.meta.user_id == user_id
    assert case.text in (request.messages[1].content or "")


def test_runs_and_failures(db: Session) -> None:
    one, two = GOLD["001"], GOLD["002"]
    # Run-major order with one worker: 001 run 1, 002 run 1, 001 run 2, 002 run 2. The second
    # answer for 002 is invalid twice (first try and repair), so that run fails.
    llm = FakeLLMClient(
        [
            answer(as_answer(one)),
            answer(as_answer(two, location="EU (remote)")),
            answer(as_answer(one)),
            answer("not json"),
            answer("still not json"),
        ]
    )

    attempts = run_attempts(
        [one, two],
        2,
        make_extractor(sessions_on(db), llm, get_eval_user(db), "extract_v2"),
        workers=1,
    )

    by_key = {(a.case_id, a.run): a for a in attempts}
    assert score_case(two.expected, by_key[("002", 1)].got).wrong_fields == ["location"]
    failed = by_key[("002", 2)]
    assert failed.got is None and (failed.error or "").startswith("invalid output:")
    assert llm.script_exhausted


def test_the_eval_user_is_created_once(db: Session) -> None:
    first = get_eval_user(db)

    assert get_eval_user(db) == first
    assert db.scalars(select(User).where(User.name == EVAL_USER)).all() == [db.get(User, first)]


def test_call_totals_count_only_this_run(db: Session) -> None:
    user_id = get_eval_user(db)
    since: datetime = db.scalar(select(text("clock_timestamp()")))
    other = User(name="someone else")
    db.add(other)
    db.flush()

    def call(user: Any, when: datetime, cost: str, status: LLMCallStatus) -> LLMCall:
        return LLMCall(
            user_id=user,
            purpose=LLMCallPurpose.EXTRACT,
            prompt_version="extract_v2",
            status=status,
            model="gpt-5-mini",
            input_tokens=100,
            output_tokens=10,
            latency_ms=1000,
            cost_usd=Decimal(cost),
            created_at=when,
        )

    db.add_all(
        [
            call(user_id, since - timedelta(minutes=5), "1.0", LLMCallStatus.OK),  # earlier run
            call(user_id, since + timedelta(seconds=1), "0.002", LLMCallStatus.OK),
            call(user_id, since + timedelta(seconds=2), "0.000", LLMCallStatus.ERROR),
            call(other.id, since + timedelta(seconds=3), "5.0", LLMCallStatus.OK),
        ]
    )
    db.flush()

    totals = call_totals(db, user_id, since)

    assert (totals.calls, totals.errors, totals.cost_usd) == (2, 1, Decimal("0.002"))
