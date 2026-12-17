"""Compare two judges on the same explanations, before one replaces the other.

    make compare-judges a=eval/reports/<old judge>.json b=eval/reports/<new judge>.json

No API calls. Make the second run by re-judging the first one's explanations:
`make judge args="--from <old judge>.json --judge-model <new model>"`. A pair whose explanations
differ between the runs is refused: the grades would measure the explanations, not the judges.
Writes eval/reports/<date>_compare-judges_<a>_vs_<b>.md and prints it.

Agreement says whether the new judge grades like the old one, not which of them is right.
"""

import argparse
import json
import re
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from eval.calibration import RUBRICS, agreement
from eval.judge import JudgeVerdict, Problem
from eval.judge_report import JudgedItem, items_from_json
from eval.run_eval import REPORTS_DIR


def compare_judges_markdown(a: dict[str, Any], b: dict[str, Any]) -> str:
    """`a` and `b` are judge runs as saved (eval/judge_report.to_json)."""
    both = _graded_by_both(items_from_json(a), items_from_json(b))
    lines = [
        f"# Judges compared: {_name(a)} vs {_name(b)}",
        "",
        f"- **A:** {_label(a)}",
        f"- **B:** {_label(b)}",
        f"- The same {len(both)} explanations, graded by both. The grades are the judges' own, "
        "before the checks in code (ADR-020), which apply to both alike.",
    ]
    if a["judge_prompt"] != b["judge_prompt"]:
        lines.append("- **The judge prompts differ too:** a difference is not the model's alone.")
    lines += [
        "",
        "## Agreement",
        "",
        "| Rubric | Exact | Within 1 | Weighted kappa | Spearman | A mean | B mean |",
        "|---|---|---|---|---|---|---|",
    ]
    for rubric in RUBRICS:
        r = agreement(
            rubric,
            [_grade(x, rubric) for _, x, _ in both],
            [_grade(y, rubric) for _, _, y in both],
        )
        kappa, rho = (
            "undefined" if v is None else f"{v:.2f}" for v in (r.kappa, r.spearman)
        )  # undefined: a judge gave every explanation the same grade
        lines.append(
            f"| {rubric} | {r.exact:.0%} | {r.within_one:.0%} | {kappa} | {rho} | "
            f"{r.human_mean:.2f} | {r.judge_mean:.2f} |"
        )
    lines += ["", "## Grades given", "", "| Rubric | Judge | 1 | 2 | 3 | 4 | 5 |"]
    lines.append("|---|---|---|---|---|---|---|")
    for rubric in RUBRICS:
        for side, verdicts in (("A", [x for _, x, _ in both]), ("B", [y for _, _, y in both])):
            counts = Counter(_grade(v, rubric) for v in verdicts)
            cells = " | ".join(str(counts[g]) for g in range(1, 6))
            lines.append(f"| {rubric} | {side} | {cells} |")
    lines += [
        "",
        "## Problems named",
        "",
        "| Problem | Both | A only | B only |",
        "|---|---|---|---|",
    ]
    for problem in Problem:
        in_a = {i.pair.id for i, x, _ in both if problem in x.problems}
        in_b = {i.pair.id for i, _, y in both if problem in y.problems}
        if in_a or in_b:
            cells = " | ".join(
                ", ".join(sorted(ids)) or "-" for ids in (in_a & in_b, in_a - in_b, in_b - in_a)
            )
            lines.append(f"| `{problem}` | {cells} |")
    lines += ["", "## Different grades", ""]
    different = [
        row for row in both if any(_grade(row[1], r) != _grade(row[2], r) for r in RUBRICS)
    ]
    if any(i.pair.held_out for i, _, _ in both):
        lines += [f"{len(different)}. Left out on purpose: these pairs are held out.", ""]
        different = []
    elif not different:
        lines += ["None.", ""]
    for item, x, y in different:
        lines += [
            f"### {item.pair.id} (overall {item.scores.overall})",
            "",
            f"> {item.explanation}",
        ]
        lines.append("")
        for rubric in RUBRICS:
            if _grade(x, rubric) != _grade(y, rubric):
                for side, verdict in (("A", x), ("B", y)):
                    grade = getattr(verdict, rubric)
                    lines.append(f"- **{side}, {rubric} {grade.score}:** {grade.reasons}")
        lines.append("")
    lines += [
        "## How to read this",
        "",
        "- Weighted kappa: 1 is perfect agreement, 0 is chance level. Spearman: whether both rank "
        "the explanations in the same order. Undefined when a judge gave one grade only.",
        "- The same judge does not repeat itself exactly either, and with 20 explanations one "
        "changed grade moves exact agreement by 5 points.",
        "- Agreement does not say which judge is right: no person has graded these.",
    ]
    return "\n".join(lines) + "\n"


def _graded_by_both(
    a: Sequence[JudgedItem], b: Sequence[JudgedItem]
) -> list[tuple[JudgedItem, JudgeVerdict, JudgeVerdict]]:
    other = {i.pair.id: i for i in b}
    shared = [(i, other[i.pair.id]) for i in a if i.pair.id in other]
    changed = [x.pair.id for x, y in shared if x.explanation != y.explanation]
    if changed:
        raise ValueError(
            f"the runs judged different explanations for {', '.join(changed)}: re-judge one "
            "run's explanations with --from"
        )
    both = [(x, x.verdict, y.verdict) for x, y in shared if x.verdict and y.verdict]
    if len(both) < 2:
        raise ValueError("need at least two explanations graded by both judges")
    return both


def _grade(verdict: JudgeVerdict, rubric: str) -> int:
    score: int = getattr(verdict, rubric).score
    return score


def _name(run: dict[str, Any]) -> str:
    return f"`{run['judge_model']}`"


def _label(run: dict[str, Any]) -> str:
    return f"{_name(run)} with `{run['judge_prompt']}` ({run['started_at'][:10]})"


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="make compare-judges", description=__doc__.split("\n")[0])
    parser.add_argument("a", type=Path, help="the current judge's run (.json)")
    parser.add_argument("b", type=Path, help="the new judge's run on the same explanations")
    parser.add_argument("--out", type=Path, default=REPORTS_DIR, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    a, b = (json.loads(p.read_text(encoding="utf-8")) for p in (args.a, args.b))
    try:
        text = compare_judges_markdown(a, b)
    except ValueError as exc:
        parser.error(str(exc))
    # The runs' own names: one judge can be compared on more than one set of explanations.
    name = f"{datetime.now(UTC):%Y-%m-%d}_compare-judges_{args.a.stem}_vs_{args.b.stem}"
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"{re.sub(r'[^A-Za-z0-9._-]', '-', name)}.md"
    path.write_text(text, encoding="utf-8")
    print(text)
    print(f"Written to {path}")


if __name__ == "__main__":
    main()
