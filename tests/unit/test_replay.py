"""Replaying recorded model answers (eval/replay.py): the client, the recording, the comparison."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.db.models import LLMCallPurpose
from app.llm.errors import LLMError
from app.llm.prompts import wrap_posting
from app.llm.types import CallMeta, Message
from eval.gold import load_gold
from eval.replay import SMOKE, SMOKE_CASES, Recording, ReplayLLMClient, differences, record
from eval.report import EvalRun, to_json
from eval.runner import Attempt

GOLD = {c.id: c for c in load_gold()}
META = CallMeta(LLMCallPurpose.EXTRACT, "extract_v3")


def ask(client: ReplayLLMClient, case_id: str) -> str:
    message = Message.user(wrap_posting(GOLD[case_id].text))  # a new random tag id every time
    response = client.chat([Message.system("prompt"), message], meta=META)
    return response.message.content or ""


def recording(answers: dict[str, list[object]]) -> Recording:
    return Recording.model_validate(
        {
            "source": "run.json",
            "prompt_version": "extract_v3",
            "model": "gpt-5-mini",
            "runs": 2,
            "answers": answers,
            "expected": {"title": 1.0},
        }
    )


def gold_answer(case_id: str, **overrides: object) -> dict[str, object]:
    return {**GOLD[case_id].expected.model_dump(mode="json"), **overrides}


def test_answers_each_posting_with_its_recorded_answers_in_run_order() -> None:
    rec = recording(
        {
            "001": [gold_answer("001", title="first"), gold_answer("001", title="second")],
            # 008 contains a fake "</posting>": it is found by its defanged text.
            "008": [gold_answer("008"), gold_answer("008")],
        }
    )
    client = ReplayLLMClient(rec, list(GOLD.values()))

    assert json.loads(ask(client, "001"))["title"] == "first"
    assert json.loads(ask(client, "008"))["title"] == GOLD["008"].expected.title
    assert json.loads(ask(client, "001"))["title"] == "second"


def test_a_recorded_failure_is_replayed_as_a_failure() -> None:
    client = ReplayLLMClient(recording({"001": [None, gold_answer("001")]}), list(GOLD.values()))

    with pytest.raises(LLMError, match="recorded extraction of case 001 failed"):
        ask(client, "001")


def test_running_out_of_answers_or_an_unknown_posting_fails_loudly() -> None:
    client = ReplayLLMClient(recording({"001": [gold_answer("001")]}), list(GOLD.values()))
    ask(client, "001")

    with pytest.raises(LLMError, match="no recorded answer left for case 001"):
        ask(client, "001")
    with pytest.raises(LLMError, match="no recorded answers for this posting"):
        ask(client, "002")
    with pytest.raises(LLMError):
        client.embed(["x"], meta=META)


def test_differences() -> None:
    expected = {"title": 1.0, "languages": 0.9}

    assert differences(expected, {"title": 1.0, "languages": 0.9}) == []
    assert differences(expected, {"title": 1.0, "languages": 0.8}) == [
        "languages: recorded 0.9000, replayed 0.8000"
    ]
    assert differences(expected, {"title": 1.0}) == ["languages: recorded 0.9000, replayed nan"]


def test_record_takes_the_cases_answers_in_run_order_and_their_scores(tmp_path: Path) -> None:
    one, two = GOLD["001"], GOLD["002"]
    wrong = one.expected.model_copy(update={"title": "Wrong title"})
    attempts = [
        Attempt("001", 2, wrong, 1.0),  # listed out of order on purpose
        Attempt("001", 1, one.expected, 1.0),
        Attempt("002", 1, two.expected, 1.0),
        Attempt("002", 2, None, 1.0, error="LLM error: timeout"),
    ]
    run = EvalRun("extract_v3", "gpt-5-mini", 2, [one, two], attempts, datetime.now(UTC), 9.0)
    path = tmp_path / "run.json"
    path.write_text(json.dumps(to_json(run)))

    rec = record(path, ["001"])

    assert [a.title if a else None for a in rec.answers["001"]] == [
        one.expected.title,
        "Wrong title",
    ]
    assert rec.expected["title"] == 0.5  # right in run 1, wrong in run 2
    with pytest.raises(ValueError, match="not in"):
        record(path, ["003"])


def test_the_smoke_recording_is_valid_and_covers_different_kinds_of_case() -> None:
    # Loading validates every answer against today's schema: a schema change shows up here.
    rec = Recording.model_validate_json(SMOKE.read_text(encoding="utf-8"))

    assert tuple(rec.answers) == SMOKE_CASES
    assert all(len(answers) == rec.runs for answers in rec.answers.values())
    tags = {t for case_id in SMOKE_CASES for t in GOLD[case_id].tags}
    assert {"baseline", "injection", "non-english"} <= tags
    assert any(score < 1.0 for score in rec.expected.values())  # scoring is really exercised
