"""Comparing two judges on the same explanations (eval/judge_compare.py). No model, no database."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from app.services.matching import score_match
from eval.judge import JudgeVerdict
from eval.judge_compare import compare_judges_markdown, main
from eval.judge_report import JudgedItem, JudgeRun, to_json
from eval.judge_set import TODAY, load_pairs, load_profiles, postings

PAIRS, PROFILES, POSTINGS = load_pairs(), load_profiles(), postings()


def run(
    model: str,
    grades: list[tuple[int, int]],
    *,
    problems: dict[int, list[str]] | None = None,
    text: str = "Explanation",
    prompt: str = "judge_v2",
) -> dict[str, Any]:
    items = []
    for n, (f, u) in enumerate(grades):
        pair = PAIRS[n]
        verdict = JudgeVerdict.model_validate(
            {
                "faithfulness": {"reasons": f"{model} F{f}", "score": f},
                "usefulness": {"reasons": f"{model} U{u}", "score": u},
                "problems": (problems or {}).get(n, []),
            }
        )
        scores = score_match(POSTINGS[pair.posting], PROFILES[pair.profile], today=TODAY)
        items.append(
            JudgedItem(pair, scores, f"{text} {pair.id}.", "gpt-5.4-mini", verdict, model, 1.0)
        )
    started = datetime(2026, 12, 16, tzinfo=UTC)
    data: dict[str, Any] = json.loads(
        json.dumps(to_json(JudgeRun("explain_v1", prompt, model, items, started, 1.0)))
    )
    return data


def test_agreement_means_problems_and_reasons() -> None:
    a = run("old", [(5, 5), (4, 5), (3, 5), (5, 5)], problems={2: ["verdict_mismatch"]})
    b = run(
        "new",
        [(5, 4), (4, 5), (3, 3), (4, 5)],
        problems={2: ["verdict_mismatch", "no_priorities"]},
    )

    text = compare_judges_markdown(a, b)

    assert text.startswith("# Judges compared: `old` vs `new`\n")
    assert "| faithfulness | 75% | 100% |" in text
    # The old judge gave usefulness 5 to everything, so it cannot rank: Spearman is undefined.
    assert "| usefulness | 50% | 75% | 0.00 | undefined | 5.00 | 4.25 |" in text
    assert "| usefulness | B | 0 | 0 | 1 | 1 | 2 |" in text
    assert "| `verdict_mismatch` | J03 | - | - |" in text
    assert "| `no_priorities` | - | - | J03 |" in text
    different = text.split("## Different grades")[1]
    assert "### J01" in different and "### J02" not in different
    assert "- **A, usefulness 5:** old U5" in different
    assert "- **B, usefulness 3:** new U3" in different
    assert "judge prompts differ" not in text


def test_different_explanations_are_refused() -> None:
    a = run("old", [(5, 5), (5, 5)])
    b = run("new", [(5, 5), (5, 5)], text="Another text")

    with pytest.raises(ValueError, match="different explanations for J01, J02"):
        compare_judges_markdown(a, b)


def test_two_judge_prompts_are_pointed_out() -> None:
    grades = [(5, 5), (4, 4)]

    text = compare_judges_markdown(run("m", grades, prompt="judge_v1"), run("m", grades))

    assert "**The judge prompts differ too:**" in text


def test_pairs_without_two_verdicts_are_left_out() -> None:
    a, b = run("old", [(5, 5), (4, 4), (3, 3)]), run("new", [(5, 5), (4, 4), (3, 3)])
    b["items"][0]["verdict"] = None

    assert "The same 2 explanations" in compare_judges_markdown(a, b)
    b["items"][1]["verdict"] = None
    with pytest.raises(ValueError, match="at least two"):
        compare_judges_markdown(a, b)


def test_held_out_explanations_are_not_shown() -> None:
    a, b = run("old", [(5, 5), (4, 4)]), run("new", [(3, 5), (4, 4)])
    for data in (a, b):
        for n, item in enumerate(data["items"], 21):
            item["pair"]["id"] = f"J{n}"

    different = compare_judges_markdown(a, b).split("## Different grades")[1]

    assert different.strip().startswith("1. Left out on purpose") and "> " not in different


def test_the_command_writes_the_report(tmp_path: Path) -> None:
    for name in ("old", "new"):
        (tmp_path / f"{name}.json").write_text(json.dumps(run(name, [(5, 5), (4, 4)])))

    main([str(tmp_path / "old.json"), str(tmp_path / "new.json"), "--out", str(tmp_path)])

    [written] = tmp_path.glob("*_compare-judges_old_vs_new.md")
    assert "None." in written.read_text(encoding="utf-8").split("## Different grades")[1]
