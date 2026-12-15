"""The eval report (eval/report.py): numbers in the tables and the errors by case."""

import json
from datetime import UTC, datetime
from decimal import Decimal

from eval.gold import HOLDOUT_DIR, GoldCase, load_gold
from eval.report import CallTotals, EvalRun, Scores, render_markdown, summary, to_json
from eval.runner import Attempt

GOLD = {c.id: c for c in load_gold()}
STARTED = datetime(2026, 11, 29, 18, 30, tzinfo=UTC)


def make_run(cases: list[GoldCase], attempts: list[Attempt], **overrides: object) -> EvalRun:
    fields: dict[str, object] = {
        "prompt_version": "extract_v2",
        "model": "gpt-5-mini",
        "runs": max(a.run for a in attempts),
        "cases": cases,
        "attempts": attempts,
        "started_at": STARTED,
        "seconds": 90.0,
        "commit": "abc1234",
        "totals": CallTotals(calls=9, errors=1, cost_usd=Decimal("0.012345")),
    }
    fields.update(overrides)
    return EvalRun(**fields)  # type: ignore[arg-type]


def two_cases_two_runs() -> EvalRun:
    """001 right twice; 002 with a dirty location in run 1 and a failure in run 2."""
    one, two = GOLD["001"], GOLD["002"]
    wrong_location = two.expected.model_copy(update={"location": "EU (remote)"})
    attempts = [
        Attempt("001", 1, one.expected, 8.0, model="gpt-5-mini-2025-08-07", tool_calls=1),
        Attempt("001", 2, one.expected, 10.0, model="gpt-5-mini-2025-08-07", tool_calls=1),
        Attempt("002", 1, wrong_location, 9.0, model="gpt-5-mini-2025-08-07", repaired=True),
        Attempt("002", 2, None, 3.0, error="invalid output: deadline: invalid date"),
    ]
    return make_run([one, two], attempts)


def test_field_scores_are_means_over_the_runs() -> None:
    fields = {f.field: f for f in Scores(two_cases_two_runs()).fields()}

    # location: run 1 has 1 of 2 right, run 2 has 1 of 2 (the failure counts as wrong).
    assert (fields["location"].score.mean, fields["location"].score.low) == (0.5, 0.5)
    # title: run 1 both right, run 2 one right.
    title = fields["title"].score
    assert (title.mean, title.low, title.high) == (0.75, 0.5, 1.0)
    # Skills: run 1 perfect; in run 2 the failed case's 3 required skills are all missed.
    required = fields["required_skills"]
    assert required.score.high == 1.0
    assert required.recall == (1.0 + 6 / 9) / 2
    assert required.precision == 1.0  # a failure adds misses, never extras


def test_the_markdown_report() -> None:
    report = render_markdown(two_cases_two_runs())

    assert report.startswith("# Extraction eval: `extract_v2` on `gpt-5-mini`\n")
    assert "2026-11-29 18:30 UTC · commit `abc1234`\n" in report
    assert "| Cases x runs | 2 x 2 = 4 extractions |" in report
    assert "| Failed extractions | 1 |" in report
    assert "| Answers repaired after a validation error | 1 |" in report
    assert "| Models reported by the API | `gpt-5-mini-2025-08-07` |" in report
    assert "| API calls (from llm_calls) | 9, 1 failed, $0.0123 |" in report
    assert "| `title` | accuracy | **0.75** | 0.50 - 1.00 |  |  |" in report
    assert "| x-or-y | 1 |" in report  # 002's kinds get their own row
    assert "unreviewed" not in report.split("## How to read this")[0]


def test_errors_by_case_count_out_of_the_runs_that_answered() -> None:
    report = render_markdown(two_cases_two_runs())
    errors = report.split("## Errors by case")[1].split("## How to read this")[0]

    assert "### 002 " in errors
    assert "- Run 2 failed: invalid output: deadline: invalid date" in errors
    assert '- `location`: wrong in 1 of 1 runs. Expected "EU", got "EU (remote)" (1x)' in errors
    assert "No errors in any run: 001." in errors
    assert "### 001" not in errors


def test_list_errors_show_how_often_each_skill_was_missed_or_added() -> None:
    gold = GOLD["001"]
    extra = gold.expected.model_copy(
        update={"required_skills": [*gold.expected.required_skills[1:], "query tuning"]}
    )
    run = make_run(
        [gold],
        [Attempt("001", 1, extra, 5.0), Attempt("001", 2, gold.expected, 5.0)],
    )

    report = render_markdown(run)

    first = gold.expected.required_skills[0]
    assert f'- `required_skills`: missing "{first}" (1/2); extra "query tuning" (1/2)' in report


def test_unreviewed_cases_are_flagged() -> None:
    case = GOLD["001"].model_copy(update={"reviewed": False})
    run = make_run([case], [Attempt("001", 1, case.expected, 5.0)], dirty=True)

    report = render_markdown(run)

    assert "> **Includes 1 unreviewed case(s).** Not for publishing" in report
    assert "commit `abc1234` with uncommitted changes" in report


def test_the_json_keeps_every_answer() -> None:
    run = two_cases_two_runs()

    data = json.loads(json.dumps(to_json(run)))  # must be plain JSON

    assert data["prompt_version"] == "extract_v2"
    assert data["totals"]["cost_usd"] == "0.012345"
    assert [(a["case_id"], a["run"]) for a in data["attempts"]] == [
        ("001", 1), ("001", 2), ("002", 1), ("002", 2),
    ]  # fmt: skip
    assert data["attempts"][2]["got"]["location"] == "EU (remote)"
    assert data["attempts"][3]["got"] is None
    assert data["cases"] == [{"id": "001", "reviewed": True}, {"id": "002", "reviewed": True}]


def test_the_terminal_summary_is_the_fields_table() -> None:
    text = summary(two_cases_two_runs())

    assert text.splitlines()[0].startswith("| Field | Metric | Mean |")
    assert "| `required_skills` | F1 |" in text


def test_spellings_that_differ_only_in_case_are_counted_together() -> None:
    gold = GOLD["001"]
    runs = [
        gold.expected.model_copy(
            update={"nice_to_have_skills": [*gold.expected.nice_to_have_skills, name]}
        )
        for name in ("healthcare software", "Healthcare software", "healthcare  software")
    ]
    run = make_run([gold], [Attempt("001", i, got, 5.0) for i, got in enumerate(runs, start=1)])

    report = render_markdown(run)

    assert '- `nice_to_have_skills`: extra "healthcare software" (3/3)' in report


def test_a_held_out_report_has_scores_but_no_errors_by_case() -> None:
    case = load_gold(HOLDOUT_DIR)[0]
    wrong = case.expected.model_copy(update={"title": "Something else"})

    report = render_markdown(make_run([case], [Attempt(case.id, 1, wrong, 5.0)]))

    assert "> **Held-out set:**" in report
    assert "| `title` | accuracy | **0.00** |" in report
    assert "Left out on purpose" in report
    assert "Something else" not in report and case.name not in report
