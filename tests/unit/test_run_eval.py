"""The eval command's options, case selection, cost estimate and safety checks
(eval/run_eval.py). The parts that call the API or the database are in the integration tests."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.llm.prompts import load_prompt
from eval.gold import load_gold
from eval.run_eval import (
    SETS,
    confirm,
    estimate_eval_cost,
    parse_args,
    report_paths,
    select_cases,
)

GOLD = load_gold()


def test_defaults() -> None:
    args = parse_args([])

    assert (args.prompt_version, args.runs, args.workers) == ("extract_v4", 3, 4)
    assert (args.model, args.limit, args.cases, args.yes) == (None, None, None, False)
    assert args.case_set == "gold"


def test_the_held_out_set_is_only_used_when_asked_for() -> None:
    assert parse_args(["--set", "holdout"]).case_set == "holdout"
    assert not any(c.held_out for c in load_gold(SETS["gold"]))
    assert all(c.held_out for c in load_gold(SETS["holdout"]))


@pytest.mark.parametrize(
    "argv",
    [
        ["--prompt-version", "profile_v1"],  # not an extraction prompt
        ["--prompt-version", "extract_v99"],
        ["--prompt-version", "../secrets"],
        ["--runs", "0"],
        ["--workers", "9"],
        ["--cases", "3,8"],
        ["--reasoning-effort", "extreme"],
        ["--set", "test"],
    ],
)
def test_bad_options_are_refused(argv: list[str]) -> None:
    with pytest.raises(SystemExit):
        parse_args(argv)


def test_cases_option() -> None:
    assert parse_args(["--cases", "003, 008"]).cases == ["003", "008"]


def test_unreviewed_cases_need_to_be_asked_for() -> None:
    cases = [GOLD[0], GOLD[1].model_copy(update={"reviewed": False}), GOLD[2]]

    assert [c.id for c in select_cases(cases)] == ["001", "003"]
    assert [c.id for c in select_cases(cases, include_unreviewed=True)] == ["001", "002", "003"]


def test_select_by_id_and_limit() -> None:
    assert [c.id for c in select_cases(GOLD, ids=["008", "003"])] == ["003", "008"]
    assert [c.id for c in select_cases(GOLD, limit=2)] == ["001", "002"]


def test_an_unknown_case_id_is_an_error() -> None:
    with pytest.raises(ValueError, match="unknown case"):
        select_cases(GOLD, ids=["001", "999"])


def test_the_estimate_grows_with_runs_and_text() -> None:
    prompt = load_prompt("extract_v2").text
    one = estimate_eval_cost("gpt-5-mini", prompt, GOLD[:1], 1)
    three = estimate_eval_cost("gpt-5-mini", prompt, GOLD[:1], 3)
    longer = GOLD[0].model_copy(update={"text": GOLD[0].text * 3})

    assert one is not None and three == one * 3
    assert estimate_eval_cost("gpt-5-mini", prompt, [longer], 1) > one  # type: ignore[operator]


def test_the_estimate_is_not_below_what_the_demos_cost() -> None:
    # The extraction demos (llm_calls, 2026-11-27/28) cost up to about $0.002 per posting of this
    # length with gpt-5-mini. An estimate below that would talk you into a bigger run than meant.
    prompt = load_prompt("extract_v2").text
    case = GOLD[0]  # 776 characters, like the demo postings

    estimate = estimate_eval_cost("gpt-5-mini", prompt, [case], 1)

    assert estimate is not None and estimate >= 0.002


def test_no_estimate_for_a_model_without_a_price() -> None:
    assert estimate_eval_cost("unknown-model", "prompt", GOLD[:1], 1) is None


@pytest.mark.parametrize(
    ("reply", "expected"), [("y", True), ("YES ", True), ("", False), ("n", False)]
)
def test_confirm(reply: str, expected: bool) -> None:
    assert confirm("Spend?", ask=lambda _: reply) is expected


def test_confirm_without_a_terminal_says_no() -> None:
    def no_terminal(_: str) -> str:
        raise EOFError

    assert confirm("Spend?", ask=no_terminal) is False


def test_report_paths_never_overwrite(tmp_path: Path) -> None:
    started = datetime(2026, 11, 29, tzinfo=UTC)

    md, raw = report_paths(tmp_path, started, "extract_v2", "org/model:1")
    assert (md.name, raw.name) == (
        "2026-11-29_extract_v2_org-model-1.md",
        "2026-11-29_extract_v2_org-model-1.json",
    )
    md.write_text("first")

    second, _ = report_paths(tmp_path, started, "extract_v2", "org/model:1")
    assert second.name == "2026-11-29_extract_v2_org-model-1_2.md"
