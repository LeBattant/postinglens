"""Comparing two eval runs from their saved answers (eval/compare.py, report.from_json)."""

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from eval.compare import compare_markdown, main, verdict
from eval.gold import HOLDOUT_DIR, GoldCase, load_gold
from eval.metrics import Spread
from eval.report import EvalRun, Scores, from_json, to_json
from eval.runner import Attempt

GOLD = load_gold()
BY_ID = {c.id: c for c in GOLD}


def run_of(prompt: str, cases: list[GoldCase], wrong_location: set[tuple[str, int]]) -> EvalRun:
    """Two runs per case, perfect except a dirty location where listed."""
    attempts = []
    for case in cases:
        for r in (1, 2):
            got = case.expected
            if (case.id, r) in wrong_location:
                got = got.model_copy(update={"location": "Somewhere (hybrid)"})
            attempts.append(Attempt(case.id, r, got, 5.0, model="gpt-5-mini-2025-08-07"))
    return EvalRun(
        prompt, "gpt-5-mini", 2, cases, attempts, datetime(2026, 11, 30, tzinfo=UTC), 60.0
    )


def test_a_saved_run_loads_back_with_the_same_scores() -> None:
    cases = [BY_ID["001"], BY_ID["008"]]
    run = run_of("extract_v2", cases, {("008", 2)})
    failed = [*run.attempts[:-1], Attempt("008", 2, None, 3.0, error="LLM error: timeout")]
    run = EvalRun(run.prompt_version, run.model, 2, cases, failed, run.started_at, 60.0)

    loaded = from_json(json.loads(json.dumps(to_json(run))), GOLD)

    assert loaded.attempts == run.attempts
    assert [f.score for f in Scores(loaded).fields()] == [f.score for f in Scores(run).fields()]


def test_a_saved_run_is_scored_against_the_current_labels() -> None:
    case = BY_ID["001"]
    run = run_of("extract_v2", [case], set())
    data = to_json(run)
    relabelled = case.model_copy(
        update={"expected": case.expected.model_copy(update={"location": "Berlin"})}
    )

    loaded = from_json(data, [relabelled])

    location = {f.field: f for f in Scores(loaded).fields()}["location"]
    assert location.score.mean == 0.0  # the answer did not change; the label did


def test_a_case_removed_from_the_gold_set_is_an_error() -> None:
    data = to_json(run_of("extract_v2", [BY_ID["001"]], set()))

    with pytest.raises(ValueError, match="no longer in the gold set: 001"):
        from_json(data, [BY_ID["002"]])


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        (Spread(0.5, 0.4, 0.6), Spread(0.8, 0.7, 0.9), "clear gain"),
        (Spread(0.8, 0.7, 0.9), Spread(0.5, 0.4, 0.6), "clear loss"),
        (Spread(0.5, 0.4, 0.7), Spread(0.6, 0.5, 0.8), "within the spread"),  # runs overlap
    ],
)
def test_verdict(a: Spread, b: Spread, expected: str) -> None:
    assert verdict(a, b) == expected


def test_the_comparison_report() -> None:
    cases = [BY_ID["001"], BY_ID["002"], BY_ID["003"]]
    # A gets 002's location wrong in both runs; B fixes it but breaks 003 in one run.
    a = run_of("extract_v2", cases, {("002", 1), ("002", 2)})
    b = run_of("extract_v3", cases, {("003", 1)})

    text = compare_markdown(a, b)

    assert text.startswith("# Comparison: `extract_v2` vs `extract_v3`\n")
    # location: A 2/3 and 2/3, B 2/3 and 3/3: B's mean is higher but its runs overlap A's.
    assert "| `location` | accuracy | 0.67 | **0.83** | +0.17 | within the spread |" in text
    assert "| 002 " in text and "| 003 " in text
    assert "1 better, 1 worse, 1 unchanged." in text


def test_only_cases_in_both_runs_are_compared() -> None:
    a = run_of("extract_v2", [BY_ID["001"], BY_ID["002"]], set())
    b = run_of("extract_v3", [BY_ID["001"]], set())

    text = compare_markdown(a, b)

    assert "- 1 cases, scored against the current gold labels." in text
    assert "- Left out, not in both runs: 002." in text
    assert "No case changed." in text


def test_main_writes_the_comparison(tmp_path: Path) -> None:
    paths = []
    for prompt in ("extract_v2", "extract_v3"):
        path = tmp_path / f"{prompt}.json"
        path.write_text(json.dumps(to_json(run_of(prompt, [BY_ID["001"]], set()))))
        paths.append(str(path))

    main([*paths, "--out", str(tmp_path)])

    [written] = tmp_path.glob("*_compare_extract_v2_vs_extract_v3.md")
    assert written.read_text(encoding="utf-8").startswith("# Comparison:")


def test_held_out_runs_compare_without_naming_cases(tmp_path: Path) -> None:
    case = load_gold(HOLDOUT_DIR)[0]
    paths = []
    for prompt, wrong in (("extract_v3", {(case.id, 1)}), ("extract_v4", set())):
        path = tmp_path / f"{prompt}.json"
        path.write_text(json.dumps(to_json(run_of(prompt, [case], wrong))))
        paths.append(str(path))

    main([*paths, "--out", str(tmp_path)])

    [written] = tmp_path.glob("*_compare_holdout_extract_v3_vs_extract_v4.md")
    text = written.read_text(encoding="utf-8")
    assert "1 better, 0 worse, 0 unchanged." in text
    assert case.name not in text


def test_a_gold_run_is_not_compared_with_a_held_out_run(tmp_path: Path) -> None:
    paths = []
    for case in (BY_ID["001"], load_gold(HOLDOUT_DIR)[0]):
        path = tmp_path / f"{case.id}.json"
        path.write_text(json.dumps(to_json(run_of("extract_v3", [case], set()))))
        paths.append(str(path))

    with pytest.raises(SystemExit):
        main([*paths, "--out", str(tmp_path)])
