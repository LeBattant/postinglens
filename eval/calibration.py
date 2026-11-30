"""Judge calibration (step 2.7): a person grades the same explanations as the judge, and the
judge's grades are compared with theirs. A judge number means something only after this.

    make grading-sheet run=eval/reports/<judge run>.json    # 1. write the sheet and grades file
    (grade every explanation in eval/calibration/human_grades.json, without the judge's report)
    make calibration run=eval/reports/<judge run>.json      # 2. compare, write the report

No API calls. Grades are tied to the exact explanation text by a hash, so a grade can never be
compared with a judge verdict on a different explanation. After a judge prompt change, re-judge
the same explanations (`make judge args="--from <judge run>.json"`) and run step 2 on the new run:
the human grades stay valid.
"""

import argparse
import hashlib
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.llm.prompts import load_prompt
from eval.judge import Problem
from eval.judge_report import JudgedItem, final, findings, items_from_json
from eval.judge_set import load_profiles, postings
from eval.run_eval import REPORTS_DIR

CALIBRATION_DIR = Path(__file__).resolve().parent / "calibration"
GRADES = CALIBRATION_DIR / "human_grades.json"
SHEET = CALIBRATION_DIR / "grading_sheet.md"
RUBRICS = ("faithfulness", "usefulness")
TO_FILL_IN = "TO FILL IN: your name, or the model that graded"


class HumanGrade(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pair: str = Field(pattern=r"^J[0-9]{2}$")
    explanation_sha256: str = Field(pattern=r"^[0-9a-f]{12}$")
    faithfulness: int | None = Field(ge=1, le=5)  # None: not graded yet
    usefulness: int | None = Field(ge=1, le=5)
    problems: list[Problem] = Field(default_factory=list)
    notes: str = ""


class HumanGrades(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Who graded, printed at the top of the report. Calibration is against a person; grades by a
    # model are a second opinion and must say so (they were, once: 2026-11-30, finding F23).
    grader: str = Field(min_length=1, max_length=200)
    judge_run: str  # the run whose explanations were graded
    grades: list[HumanGrade]


def explanation_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


# --- agreement -------------------------------------------------------------------------------


def weighted_kappa(a: Sequence[int], b: Sequence[int], *, k: int = 5) -> float | None:
    """Cohen's kappa with quadratic weights on a 1..k scale: 1 is perfect agreement, 0 is what
    chance would give, and a disagreement of 2 points counts four times one of 1 point. None
    when it is undefined: both raters gave every item the same grade."""
    if len(a) != len(b) or not a:
        raise ValueError("need two equally long, non-empty lists of grades")
    n = len(a)
    pa = [sum(x == i for x in a) / n for i in range(1, k + 1)]
    pb = [sum(x == i for x in b) / n for i in range(1, k + 1)]

    def weight(i: int, j: int) -> float:
        return (i - j) ** 2 / (k - 1) ** 2

    observed = sum(weight(x, y) for x, y in zip(a, b, strict=True)) / n
    expected = sum(
        weight(i, j) * pa[i - 1] * pb[j - 1] for i in range(1, k + 1) for j in range(1, k + 1)
    )
    return None if expected == 0 else 1 - observed / expected


def spearman(a: Sequence[int], b: Sequence[int]) -> float | None:
    """Rank correlation, ties given their average rank. None when one rater gave every item the
    same grade: a constant cannot be correlated with anything."""
    if len(a) != len(b) or len(a) < 2:
        raise ValueError("need two equally long lists of at least two grades")
    ra, rb = _ranks(a), _ranks(b)
    ma, mb = fmean(ra), fmean(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb, strict=True))
    va = sum((x - ma) ** 2 for x in ra)
    vb = sum((y - mb) ** 2 for y in rb)
    return None if va == 0 or vb == 0 else cov / (va * vb) ** 0.5


def _ranks(values: Sequence[int]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for m in range(i, j + 1):
            ranks[order[m]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


@dataclass(frozen=True, slots=True)
class RubricAgreement:
    rubric: str
    n: int
    exact: float
    within_one: float
    kappa: float | None
    spearman: float | None
    human_mean: float
    judge_mean: float
    confusion: dict[tuple[int, int], int]  # (human, judge) -> count


def agreement(rubric: str, human: Sequence[int], judge: Sequence[int]) -> RubricAgreement:
    pairs = list(zip(human, judge, strict=True))
    confusion: dict[tuple[int, int], int] = {}
    for pair in pairs:
        confusion[pair] = confusion.get(pair, 0) + 1
    return RubricAgreement(
        rubric=rubric,
        n=len(pairs),
        exact=sum(h == j for h, j in pairs) / len(pairs),
        within_one=sum(abs(h - j) <= 1 for h, j in pairs) / len(pairs),
        kappa=weighted_kappa(human, judge),
        spearman=spearman(human, judge) if len(pairs) >= 2 else None,
        human_mean=fmean(human),
        judge_mean=fmean(judge),
        confusion=confusion,
    )


# --- the grading sheet -----------------------------------------------------------------------


def rubric_text(judge_prompt: str) -> str:
    """The judge's own rubrics and problem names, so the person grades on the same scale."""
    text = load_prompt(judge_prompt).text
    start = text.index("Faithfulness:")
    end = text.index("Write the reasons")
    return text[start:end].strip()


def grading_sheet(items: Sequence[JudgedItem], judge_prompt: str) -> str:
    """Everything the judge saw, nothing the judge said. Pair notes are left out too: they say
    what a pair was chosen for ("Strong fit"), which would steer the grade."""
    profiles, requirements = load_profiles(), postings()
    lines = [
        "# Grading sheet",
        "",
        "Grade each explanation from 1 to 5 for faithfulness and usefulness, and list the "
        "problems you see, in `eval/calibration/human_grades.json`. Grade from this sheet only: "
        "do not open the judge's report until you are done, or your grades stop being an "
        "independent check.",
        "",
        "The scores in the match data are correct by definition; grade the explanation against "
        "them.",
        "",
        "## The rubrics (the same text the judge gets)",
        "",
        rubric_text(judge_prompt),
        "",
    ]
    for item in items:
        if item.explanation is None:
            continue
        posting = requirements[item.pair.posting]
        profile = profiles[item.pair.profile]
        s = item.scores
        lines += [
            "---",
            "",
            f"## {item.pair.id}",
            "",
            f"**Posting:** {posting.title} at {posting.company or 'an unnamed company'}"
            f" ({posting.location or 'no location'}, {posting.work_mode or 'work mode not stated'},"
            f" seniority {posting.seniority or 'not stated'}).",
            "",
            f"**Overall score: {s.overall}**",
            "",
            f"- Required skills matched: {_skills(s.matched_required)}",
            f"- Required skills missing: {', '.join(s.missing_required) or 'none'}",
            f"- Nice-to-have matched: {_skills(s.matched_nice_to_have)}",
            f"- Nice-to-have missing: {', '.join(s.missing_nice_to_have) or 'none'}",
            f"- Languages matched: {', '.join(s.matched_languages) or 'none'}; "
            f"missing (required only): {', '.join(s.missing_languages) or 'none'}",
            f"- Candidate's years of experience: {s.candidate_years}",
            "",
            "| Dimension | Score | Detail |",
            "|---|---|---|",
            *[
                f"| {d.dimension.value} | "
                f"{'not compared' if d.score is None else f'{d.score:.2f}'} | {d.detail} |"
                for d in s.dimensions
            ],
            "",
            f"**Candidate:** {profile.summary or ''} Prefers "
            f"{', '.join(profile.preferences.work_modes) or 'any work mode'} in "
            f"{', '.join(profile.preferences.locations) or 'any location'}; seniority "
            f"{', '.join(profile.preferences.seniority) or 'not stated'}. Jobs: "
            + "; ".join(
                f"{j.title} at {j.company} ({j.start} to {j.end or 'now'})"
                for j in profile.experience
            )
            + ".",
            "",
            "**Explanation:**",
            "",
            f"> {item.explanation}",
            "",
        ]
    return "\n".join(lines).rstrip() + "\n"


def grades_template(
    items: Sequence[JudgedItem], judge_run: str, existing: HumanGrades | None
) -> HumanGrades:
    """One entry per explanation. Grades already given for the same explanation text are kept."""
    kept = {(g.pair, g.explanation_sha256): g for g in existing.grades} if existing else {}
    grades = []
    for item in items:
        if item.explanation is None:
            continue
        digest = explanation_hash(item.explanation)
        grades.append(
            kept.get(
                (item.pair.id, digest),
                HumanGrade(
                    pair=item.pair.id, explanation_sha256=digest, faithfulness=None, usefulness=None
                ),
            )
        )
    return HumanGrades(
        grader=existing.grader if existing else TO_FILL_IN, judge_run=judge_run, grades=grades
    )


def _skills(matches: Sequence[Any]) -> str:
    return ", ".join(f"{m.skill} (via {m.via})" if m.via else m.skill for m in matches) or "none"


# --- the report ------------------------------------------------------------------------------


def calibration_report(items: Sequence[JudgedItem], human: HumanGrades, judge_run: str) -> str:
    by_pair = {i.pair.id: i for i in items}
    stale = [
        g.pair
        for g in human.grades
        if g.pair in by_pair
        and (
            by_pair[g.pair].explanation is None
            or explanation_hash(by_pair[g.pair].explanation or "") != g.explanation_sha256
        )
    ]
    if stale:
        raise ValueError(
            f"graded explanations differ from this run's for {', '.join(stale)}: compare with "
            f"the run that was graded ({human.judge_run}) or a re-judge of it (--from)"
        )
    both = [
        (g, by_pair[g.pair])
        for g in human.grades
        if g.pair in by_pair
        and by_pair[g.pair].verdict is not None
        and g.faithfulness is not None
        and g.usefulness is not None
    ]
    if len(both) < 2:
        raise ValueError("need at least two explanations graded by both the grader and the judge")
    if human.grader == TO_FILL_IN:
        raise ValueError(f'say who graded: set "grader" in the grades file ({TO_FILL_IN!r})')
    judge_model = next(i.judge_model for _, i in both)
    lines = [
        f"# Judge calibration: `{judge_run}`",
        "",
        f"**Grader:** {human.grader}",
        "",
        f"{len(both)} explanations graded by the grader and by the judge (`{judge_model}`)"
        + (
            f"; {len(human.grades) - len(both)} not graded by both, left out."
            if len(human.grades) > len(both)
            else "."
        ),
        "",
        "## Agreement",
        "",
        "| Rubric | Exact | Within 1 | Weighted kappa | Spearman | Grader mean | Judge mean |",
        "|---|---|---|---|---|---|---|",
    ]
    # Two judge sides: its own grades, and the final ones after the checks in code (ADR-020).
    finals = {i.pair.id: f for _, i in both if (f := final(i))}
    results = []
    for rubric in RUBRICS:
        human_scores = [getattr(g, rubric) for g, _ in both]
        judge_scores = [getattr(i.verdict, rubric).score for _, i in both if i.verdict]
        final_scores = [getattr(finals[i.pair.id], rubric) for _, i in both]
        for label, scores in (("judge", judge_scores), ("final", final_scores)):
            r = agreement(f"{rubric}, {label}", human_scores, scores)
            results.append(r)
            lines.append(
                f"| {r.rubric} | {r.exact:.0%} | {r.within_one:.0%} | {_num(r.kappa)} | "
                f"{_num(r.spearman)} | {r.human_mean:.2f} | {r.judge_mean:.2f} |"
            )
    lines += [
        "",
        "*judge*: the judge's own grades. *final*: the same, lowered to the rubric's cap where "
        "a check in code proves a violation.",
        "",
        *_notes(results),
        "",
    ]
    for r in (x for x in results if x.rubric.endswith(", final")):
        lines += [f"### {r.rubric}: grader (rows) vs judge (columns)", ""]
        lines += ["| | 1 | 2 | 3 | 4 | 5 |", "|---|---|---|---|---|---|"]
        for h in range(1, 6):
            cells = " | ".join(str(r.confusion.get((h, j), "")) for j in range(1, 6))
            lines.append(f"| **{h}** | {cells} |")
        lines.append("")
    lines += [
        "## Problems",
        "",
        "| Problem | Both | Grader only | Judge or code only |",
        "|---|---|---|---|",
    ]
    for problem in Problem:
        person = {g.pair for g, _ in both if problem in g.problems}
        judge = {pair for pair, f in finals.items() if problem in f.problems}
        if person or judge:
            lines.append(
                f"| `{problem}` | {_ids(person & judge)} | {_ids(person - judge)} | "
                f"{_ids(judge - person)} |"
            )
    lines += ["", "## Disagreements of 2 points or more (final grades)", ""]
    far = [
        (g, i, v, finals[i.pair.id])
        for g, i in both
        if (v := i.verdict)
        and any(abs(getattr(g, r) - getattr(finals[i.pair.id], r)) >= 2 for r in RUBRICS)
    ]
    if not far:
        lines += ["None.", ""]
    for g, i, v, f in far:
        checks = "; ".join(f"`{x.problem}` ({x.evidence})" for x in findings(i))
        lines += [
            f"### {i.pair.id}",
            "",
            f"> {i.explanation}",
            "",
            f"- Grader: faithfulness {g.faithfulness}, usefulness {g.usefulness}"
            + (f". {g.notes}" if g.notes else ""),
            f"- Judge: faithfulness {v.faithfulness.score} ({v.faithfulness.reasons}); "
            f"usefulness {v.usefulness.score} ({v.usefulness.reasons})",
            f"- Final: faithfulness {f.faithfulness}, usefulness {f.usefulness}"
            + (f" (checks in code: {checks})" if checks else ""),
            "",
        ]
    lines += [
        "## How to read this",
        "",
        "- **Exact / within 1:** how often the judge gave the grader's grade, or one point off.",
        "- **Weighted kappa** (quadratic): agreement beyond chance, 1 perfect, 0 chance level; "
        "a 2-point disagreement counts four times a 1-point one. Undefined when both gave every "
        "explanation the same grade.",
        "- **Spearman:** whether the judge ranks explanations in the same order as the grader. "
        "Undefined when either gave every explanation the same grade, which also means that "
        "rater cannot tell explanations apart.",
        "- With about 20 explanations these numbers are rough: one changed grade moves exact "
        "agreement by 5 points.",
    ]
    return "\n".join(lines).rstrip() + "\n"


def _notes(results: Sequence[RubricAgreement]) -> list[str]:
    notes = []
    for r in results:
        judge_grades = {j for (_, j) in r.confusion}
        if len(judge_grades) == 1:
            notes.append(
                f"- **{r.rubric}:** the judge gave every explanation a {judge_grades.pop()}, so "
                "it cannot tell good explanations from weak ones on this rubric."
            )
        gap = r.judge_mean - r.human_mean
        if abs(gap) >= 0.5:
            notes.append(
                f"- **{r.rubric}:** the judge is {'more lenient' if gap > 0 else 'stricter'} "
                f"than the grader by {abs(gap):.2f} points on average."
            )
    return notes or ["No systematic difference between the judge and the grader."]


def _num(value: float | None) -> str:
    return "undefined" if value is None else f"{value:.2f}"


def _ids(ids: set[str]) -> str:
    return ", ".join(sorted(ids)) or "-"


# --- the command -----------------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m eval.calibration", description=__doc__)
    parser.add_argument("command", choices=["sheet", "report"])
    parser.add_argument("run", type=Path, help="a judge run's .json")
    parser.add_argument(
        "--grades", type=Path, default=GRADES, help=f"the grades file (default {GRADES.name})"
    )
    parser.add_argument("--sheet", type=Path, default=SHEET, help=argparse.SUPPRESS)
    parser.add_argument("--out", type=Path, default=REPORTS_DIR, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    data = json.loads(args.run.read_text(encoding="utf-8"))
    items = items_from_json(data)
    run_name = args.run.as_posix()
    existing = (
        HumanGrades.model_validate_json(args.grades.read_text(encoding="utf-8"))
        if args.grades.exists()
        else None
    )

    if args.command == "sheet":
        args.sheet.parent.mkdir(parents=True, exist_ok=True)
        args.sheet.write_text(grading_sheet(items, data["judge_prompt"]), encoding="utf-8")
        template = grades_template(items, run_name, existing)
        args.grades.write_text(template.model_dump_json(indent=2) + "\n", encoding="utf-8")
        graded = sum(g.faithfulness is not None for g in template.grades)
        total = len(template.grades)
        print(f"Sheet: {args.sheet}\nGrades: {args.grades} ({graded} of {total} graded)")
        return

    if existing is None:
        raise SystemExit(f"No grades yet: run `make grading-sheet run={run_name}` first.")
    try:
        text = calibration_report(items, existing, run_name)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    # The grades file is in the name: grades by a person and by a model must never be confused.
    stem = re.sub(
        r"[^A-Za-z0-9._-]",
        "-",
        f"{datetime.now(UTC):%Y-%m-%d}_calibration_{args.run.stem}_{args.grades.stem}",
    )
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"{stem}.md"
    path.write_text(text, encoding="utf-8")
    print(text)
    print(f"Written to {path}")


if __name__ == "__main__":
    main()
