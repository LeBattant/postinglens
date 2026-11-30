"""The judge run on Postgres: the real explain and judge code, fake models (eval/run_judge.py)."""

import json
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import LLMCallPurpose, Profile
from app.llm.errors import LLMError
from eval.judge_set import load_pairs, load_profiles, postings
from eval.run_eval import get_eval_user
from eval.run_judge import make_worker
from tests.fakes import FakeLLMClient, answer, tool_calls

PAIR = load_pairs()[0]
VERDICT = {
    "faithfulness": {"reasons": "Supported.", "score": 5},
    "usefulness": {"reasons": "Clear.", "score": 4},
    "problems": [],
}


def sessions_on(db: Session) -> Any:
    connection = db.connection()
    return lambda: Session(bind=connection, join_transaction_mode="create_savepoint")


def worker(db: Session, explainer: FakeLLMClient, judge: FakeLLMClient, **kwargs: Any) -> Any:
    return make_worker(
        sessions_on(db),
        explainer=explainer,
        judge=judge,
        user_id=get_eval_user(db),
        explain_prompt="explain_v1",
        judge_prompt="judge_v1",
        profiles=load_profiles(),
        requirements=postings(),
        **kwargs,
    )


def profiles_in(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Profile)) or 0


def test_explain_then_judge_with_the_profile_readable_by_the_explainer(db: Session) -> None:
    explainer = FakeLLMClient(
        [
            tool_calls(("get_profile_section", {"section": "experience"})),
            answer({"explanation": "You fit this role well."}),
        ]
    )
    judge = FakeLLMClient([answer(VERDICT)])
    before = profiles_in(db)

    item = worker(db, explainer, judge)(PAIR)

    assert item.error is None
    assert item.explanation == "You fit this role well."
    assert item.verdict is not None and item.verdict.faithfulness.score == 5
    # The tool read the pair's profile: its result went back to the model.
    tool_result = explainer.chat_requests[1].messages[-1].content or ""
    assert json.loads(tool_result)["content"][0]["company"] == "Ostwind Mobility"
    # The judge saw that explanation, and the profile row did not outlive the pair.
    assert "You fit this role well." in (judge.chat_requests[0].messages[1].content or "")
    assert judge.chat_requests[0].meta.purpose == LLMCallPurpose.JUDGE
    assert profiles_in(db) == before


def test_a_failed_explainer_is_recorded_and_the_judge_is_not_called(db: Session) -> None:
    judge = FakeLLMClient()

    item = worker(db, FakeLLMClient([LLMError("down")]), judge)(PAIR)

    assert item.explanation is None and item.verdict is None
    assert item.error == "explainer: down"
    assert judge.chat_requests == []


def test_a_failed_judge_keeps_the_explanation(db: Session) -> None:
    explainer = FakeLLMClient([answer({"explanation": "You fit."})])

    item = worker(db, explainer, FakeLLMClient([answer("not json"), answer("still not json")]))(
        PAIR
    )

    assert item.explanation == "You fit." and item.verdict is None
    assert (item.error or "").startswith("judge: invalid output")


def test_re_judging_uses_the_saved_explanation_and_never_the_explainer(db: Session) -> None:
    explainer = FakeLLMClient([answer({"explanation": "First."})])
    first = worker(db, explainer, FakeLLMClient([answer(VERDICT)]))(PAIR)
    untouched = FakeLLMClient()  # any call to it fails the test

    again = worker(db, untouched, FakeLLMClient([answer(VERDICT)]), saved={PAIR.id: first})(PAIR)

    assert again.explanation == "First." and again.scores == first.scores
    assert untouched.chat_requests == []
