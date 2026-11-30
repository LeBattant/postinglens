"""Judge calibration (eval/calibration.py): agreement maths, the grading sheet, the grades file
and the report. No model, no database."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from app.services.matching import score_match
from eval.calibration import (
    TO_FILL_IN,
    HumanGrade,
    HumanGrades,
    calibration_report,
    explanation_hash,
    grades_template,
    grading_sheet,
    main,
    spearman,
    weighted_kappa,
)
from eval.judge import JudgeVerdict
from eval.judge_report import JudgedItem, JudgeRun, to_json
from eval.judge_set import TODAY, load_pairs, load_profiles, postings

PAIRS = load_pairs()
PROFILES = load_profiles()
POSTINGS = postings()


def verdict(faithfulness: int, usefulness: int, problems: list[str] | None = None) -> JudgeVerdict:
    return JudgeVerdict.model_validate(
        {
            "faithfulness": {"reasons": f"JUDGE-REASON-F{faithfulness}", "score": faithfulness},
            "usefulness": {"reasons": f"JUDGE-REASON-U{usefulness}", "score": usefulness},
            "problems": problems or [],
        }
    )


def items(
    grades: list[tuple[int, int]], problems: dict[int, list[str]] | None = None
) -> list[JudgedItem]:
    out = []
    for n, (f, u) in enumerate(grades):
        pair = PAIRS[n]
        scores = score_match(POSTINGS[pair.posting], PROFILES[pair.profile], today=TODAY)
        v = verdict(f, u, (problems or {}).get(n))
        out.append(
            JudgedItem(pair, scores, f"Explanation {pair.id}.", "gpt-5-mini", v, "gpt-5.1", 5.0)
        )
    return out


def human(judged: list[JudgedItem], grades: list[tuple[int, int]], **extra: Any) -> HumanGrades:
    return HumanGrades(
        grader="Test person",
        judge_run="run.json",
        grades=[
            HumanGrade(
                pair=i.pair.id,
                explanation_sha256=explanation_hash(i.explanation or ""),
                faithfulness=f,
                usefulness=u,
                **extra.get(i.pair.id, {}),
            )
            for i, (f, u) in zip(judged, grades, strict=True)
        ],
    )


# --- agreement maths ------------------------------------------------------------------------


def test_kappa_is_1_for_identical_grades_and_minus_1_for_opposite_ones() -> None:
    assert weighted_kappa([1, 2, 3, 4, 5], [1, 2, 3, 4, 5]) == pytest.approx(1.0)
    # Worked by hand: observed weighted disagreement 1, expected 0.5, so 1 - 1/0.5.
    assert weighted_kappa([1, 5], [5, 1]) == pytest.approx(-1.0)


def test_kappa_is_0_when_agreement_is_what_chance_gives() -> None:
    # A judge that always says 5: observed and expected disagreement are both 1/48.
    assert weighted_kappa([5, 5, 4], [5, 5, 5]) == pytest.approx(0.0)


def test_kappa_is_undefined_when_both_give_one_grade_only() -> None:
    assert weighted_kappa([5, 5, 5], [5, 5, 5]) is None


def test_kappa_counts_a_two_point_miss_four_times_a_one_point_miss() -> None:
    one_off = weighted_kappa([1, 2, 3, 4, 5], [2, 2, 3, 4, 5])
    two_off = weighted_kappa([1, 2, 3, 4, 5], [3, 2, 3, 4, 5])

    assert one_off is not None and two_off is not None and two_off < one_off


def test_spearman() -> None:
    assert spearman([1, 2, 3], [1, 2, 3]) == pytest.approx(1.0)
    assert spearman([1, 2, 3], [3, 2, 1]) == pytest.approx(-1.0)
    # Ties take their average rank: [1.5, 1.5, 3] against [1, 2, 3].
    assert spearman([1, 1, 2], [1, 2, 3]) == pytest.approx(1.5 / 3**0.5)
    assert spearman([5, 5, 5], [1, 2, 3]) is None  # a constant correlates with nothing


@pytest.mark.parametrize("function", [weighted_kappa, spearman])
def test_lists_must_be_the_same_length(function: Any) -> None:
    with pytest.raises(ValueError):
        function([1, 2], [1, 2, 3])


# --- the sheet and the grades file ----------------------------------------------------------


def test_the_sheet_shows_what_the_judge_saw_and_nothing_it_said() -> None:
    judged = items([(3, 5), (5, 4)])
    judged.append(
        JudgedItem(PAIRS[2], judged[0].scores, None, None, None, None, 1.0, error="explainer: x")
    )

    sheet = grading_sheet(judged, "judge_v1")

    assert "> Explanation J01." in sheet and "> Explanation J02." in sheet
    assert "## J03" not in sheet  # no explanation, nothing to grade
    assert "JUDGE-REASON" not in sheet
    assert PAIRS[0].note not in sheet  # the note says what the pair was chosen for
    assert "Faithfulness: is everything the explanation says true" in sheet  # the judge's rubric
    assert f"**Overall score: {judged[0].scores.overall}**" in sheet


def test_the_template_keeps_grades_for_unchanged_explanations_only() -> None:
    judged = items([(5, 5), (5, 5)])
    earlier = human(judged, [(4, 3), (2, 2)], J01={"notes": "kept"})
    changed = [judged[0], JudgedItem(**{**_fields(judged[1]), "explanation": "A new text."})]

    template = grades_template(changed, "run.json", earlier)

    first, second = template.grades
    assert (first.faithfulness, first.notes) == (4, "kept")
    assert (second.faithfulness, second.usefulness) == (None, None)  # new text, new grade
    assert second.explanation_sha256 == explanation_hash("A new text.")


def _fields(item: JudgedItem) -> dict[str, Any]:
    return {f: getattr(item, f) for f in JudgedItem.__dataclass_fields__}


# --- the report ------------------------------------------------------------------------------


def test_the_report_with_a_judge_that_always_says_5_for_usefulness() -> None:
    judge_grades = [(5, 5), (3, 5), (5, 5), (4, 5)]
    person_grades = [(5, 3), (3, 2), (4, 4), (2, 3)]
    judged = items(judge_grades, problems={1: ["verdict_mismatch"]})
    grades = human(
        judged,
        person_grades,
        J02={"problems": ["verdict_mismatch", "internal_terms"], "notes": "Uses field names."},
    )

    report = calibration_report(judged, grades, "run.json")

    # faithfulness: exact 2 of 4 (J01, J02); within one 3 of 4 (J04 is 2 off).
    assert "| faithfulness, judge | 50% | 75% |" in report
    # usefulness: never exact, within one only J03; Spearman undefined for a constant judge.
    assert "| usefulness, judge | 0% | 25% | 0.00 | undefined | 3.00 | 5.00 |" in report
    # No code check fires on these explanations, so the final grades are the judge's.
    assert "| usefulness, final | 0% | 25% | 0.00 | undefined | 3.00 | 5.00 |" in report
    assert "**Grader:** Test person" in report
    assert "the judge gave every explanation a 5" in report
    assert "more lenient than the grader by 2.00 points" in report
    assert "| `verdict_mismatch` | J02 | - | - |" in report
    assert "| `internal_terms` | - | J02 | - |" in report
    # Disagreements of 2+: J01 (usefulness), J02 (usefulness), J04 (faithfulness).
    far = report.split("## Disagreements of 2 points or more (final grades)")[1]
    assert "### J01" in far and "### J02" in far and "### J04" in far and "### J03" not in far
    assert "Uses field names." in far and "JUDGE-REASON-U5" in far


def test_a_grade_for_a_different_explanation_is_refused() -> None:
    judged = items([(5, 5), (5, 5)])
    grades = human(judged, [(5, 5), (4, 4)])
    rejudged = [judged[0], JudgedItem(**{**_fields(judged[1]), "explanation": "Rewritten."})]

    with pytest.raises(ValueError, match="differ from this run's for J02"):
        calibration_report(rejudged, grades, "other.json")


def test_ungraded_explanations_are_left_out_and_counted() -> None:
    judged = items([(5, 5), (4, 4), (3, 3)])
    grades = human(judged, [(5, 5), (4, 4), (3, 3)])
    grades.grades[2] = grades.grades[2].model_copy(update={"faithfulness": None})

    report = calibration_report(judged, grades, "run.json")

    assert "2 explanations graded by the grader and by the judge" in report
    assert "1 not graded by both, left out." in report


def test_at_least_two_graded_explanations_are_needed() -> None:
    judged = items([(5, 5)])

    with pytest.raises(ValueError, match="at least two"):
        calibration_report(judged, human(judged, [(5, 5)]), "run.json")


def test_sheet_then_report_through_the_command(tmp_path: Path) -> None:
    judged = items([(5, 5), (3, 4)])
    run = JudgeRun(
        "explain_v1", "judge_v1", "gpt-5.1", judged, datetime(2026, 11, 30, tzinfo=UTC), 9.0
    )
    run_path = tmp_path / "judge.json"
    run_path.write_text(json.dumps(to_json(run)))
    paths = [
        "--grades",
        str(tmp_path / "g.json"),
        "--sheet",
        str(tmp_path / "s.md"),
        "--out",
        str(tmp_path),
    ]

    main(["sheet", str(run_path), *paths])
    data = json.loads((tmp_path / "g.json").read_text())
    data["grader"] = "Test person"
    for g, (f, u) in zip(data["grades"], [(5, 5), (2, 4)], strict=True):
        g["faithfulness"], g["usefulness"] = f, u
    (tmp_path / "g.json").write_text(json.dumps(data))
    main(["report", str(run_path), *paths])

    [report] = tmp_path.glob("*_calibration_judge_g.md")  # the grades file is in the name
    assert "| faithfulness, judge | 50% | 100% |" in report.read_text(encoding="utf-8")


def test_the_report_needs_to_know_who_graded() -> None:
    # F23: grades by a model were once filled in as a person's. The grader is always named.
    judged = items([(5, 5), (4, 4)])
    grades = human(judged, [(5, 5), (4, 4)]).model_copy(update={"grader": TO_FILL_IN})

    with pytest.raises(ValueError, match="say who graded"):
        calibration_report(judged, grades, "run.json")


def test_a_new_grades_file_asks_who_graded() -> None:
    template = grades_template(items([(5, 5)]), "run.json", None)

    assert template.grader == TO_FILL_IN
