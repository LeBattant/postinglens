"""Compare two eval runs from their saved answers (the .json next to each report).

    make compare a=eval/reports/<baseline>.json b=eval/reports/<candidate>.json

No API calls. Both runs are scored again against the current gold labels, so a label fixed
after the first run does not count as a model improvement. Only cases in both runs are compared.
Writes eval/reports/<date>_compare_<a>_vs_<b>.md and prints it.

With 3 runs a mean alone says little (finding F8), so each change is also classed by the runs:
"clear" when every run of one side beats every run of the other, otherwise "within the spread".
"""

import argparse
import json
import re
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from eval.gold import HOLDOUT_DIR, load_gold
from eval.metrics import CaseScore, Spread, accuracy, micro_prf
from eval.report import EvalRun, Scores, from_json, restrict_run

REPORTS_DIR = Path(__file__).resolve().parent / "reports"


def verdict(a: Spread, b: Spread) -> str:
    if b.low > a.high:
        return "clear gain"
    if b.high < a.low:
        return "clear loss"
    return "within the spread"


def label(run: EvalRun) -> str:
    # The commit tells two runs of one prompt apart when the code around it changed (ADR-018).
    return (
        f"`{run.prompt_version}` on `{run.model}` ({run.started_at:%Y-%m-%d}, {run.runs} runs, "
        f"commit `{run.commit or 'unknown'}`{' with uncommitted changes' if run.dirty else ''})"
    )


def compare_markdown(a: EvalRun, b: EvalRun) -> str:
    common = {c.id for c in a.cases} & {c.id for c in b.cases}
    only = sorted(({c.id for c in a.cases} | {c.id for c in b.cases}) - common)
    a, b = restrict_run(a, common), restrict_run(b, common)
    sa, sb = Scores(a), Scores(b)
    lines = [
        f"# Comparison: `{a.prompt_version}` vs `{b.prompt_version}`",
        "",
        f"- **A:** {label(a)}",
        f"- **B:** {label(b)}",
        f"- {len(common)} cases, scored against the current gold labels.",
    ]
    if only:
        lines.append(f"- Left out, not in both runs: {', '.join(only)}.")
    unreviewed = sum(not c.reviewed for c in a.cases)
    if unreviewed:
        lines.append(f"- **Includes {unreviewed} unreviewed case(s): not for publishing.**")
    if a.totals and b.totals:
        lines.append(
            f"- Cost: A ${a.totals.cost_usd:.4f}, B ${b.totals.cost_usd:.4f} "
            f"({a.totals.calls} and {b.totals.calls} API calls)."
        )
    lines += ["", *_fields(sa, sb), "", *_tags(sa, sb), "", *_cases(sa, sb), ""]
    lines += [
        "## How to read this",
        "",
        "- Scores are means over the runs (accuracy for single values, F1 for lists).",
        "- **Clear gain / loss:** every run of B is above (or below) every run of A. Otherwise "
        "the change is within the run-to-run spread, and more runs would be needed to call it.",
        "- Cases: wrong fields summed over all runs (a field wrong in 3 runs counts 3).",
    ]
    return "\n".join(lines) + "\n"


def _fields(sa: Scores, sb: Scores) -> list[str]:
    lines = [
        "## Fields",
        "",
        "| Field | Metric | A | B | Change | Verdict |",
        "|---|---|---|---|---|---|",
    ]
    for fa, fb in zip(sa.fields(), sb.fields(), strict=True):
        metric = "accuracy" if fa.precision is None else "F1"
        change = fb.score.mean - fa.score.mean
        lines.append(
            f"| `{fa.field}` | {metric} | {fa.score.mean:.2f} | **{fb.score.mean:.2f}** | "
            f"{change:+.2f} | {verdict(fa.score, fb.score)} |"
        )
    return lines


def _tags(sa: Scores, sb: Scores) -> list[str]:
    lines = [
        "## By kind of case",
        "",
        "A → B, means over the runs.",
        "",
        "| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |",
        "|---|---|---|---|---|---|",
    ]
    for tag in sorted({t for c in sa.run.cases for t in c.tags}):
        cases = [c for c in sa.run.cases if tag in c.tags]
        cells = []
        for metric in (_single, _required_f1, _nice_f1, _languages_f1):
            va, vb = sa.per_run(cases, metric).mean, sb.per_run(cases, metric).mean
            cells.append(f"{va:.2f} → {vb:.2f}")
        lines.append(f"| {tag} | {len(cases)} | {' | '.join(cells)} |")
    return lines


def _single(scores: list[CaseScore]) -> float:
    return accuracy(v for x in scores for v in x.scalars.values())


def _required_f1(scores: list[CaseScore]) -> float:
    return micro_prf(x.lists["required_skills"] for x in scores).f1


def _nice_f1(scores: list[CaseScore]) -> float:
    return micro_prf(x.lists["nice_to_have_skills"] for x in scores).f1


def _languages_f1(scores: list[CaseScore]) -> float:
    return micro_prf(x.lists["languages"] for x in scores).f1


def _cases(sa: Scores, sb: Scores) -> list[str]:
    def wrong(s: Scores, case_id: str) -> int:
        return sum(len(v.wrong_fields) for (cid, _), v in s.by_key.items() if cid == case_id)

    rows = [(c, wrong(sa, c.id), wrong(sb, c.id)) for c in sa.run.cases]
    better = sorted((r for r in rows if r[2] < r[1]), key=lambda r: r[2] - r[1])
    worse = sorted((r for r in rows if r[2] > r[1]), key=lambda r: r[1] - r[2])
    lines = ["## Cases that changed", ""]
    if not (better or worse):
        return [*lines, "No case changed."]
    same = len(rows) - len(better) - len(worse)
    total = f"{len(better)} better, {len(worse)} worse, {same} unchanged."
    if sa.run.held_out:  # only the count, as in the report (eval/LABELLING.md)
        return [*lines, total]
    lines += ["| Case | Wrong fields A | Wrong fields B |", "|---|---|---|"]
    for case, wa, wb in [*better, *worse]:
        lines.append(f"| {case.id} {case.name} | {wa} | {wb} |")
    return [*lines, "", total]


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="make compare", description=__doc__.split("\n")[0])
    parser.add_argument("a", type=Path, help="the baseline run's .json")
    parser.add_argument("b", type=Path, help="the candidate run's .json")
    parser.add_argument("--out", type=Path, default=REPORTS_DIR, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    gold = [*load_gold(), *load_gold(HOLDOUT_DIR)]
    a, b = (from_json(json.loads(p.read_text(encoding="utf-8")), gold) for p in (args.a, args.b))
    if a.held_out != b.held_out:
        parser.error("one run is on the gold set and the other on the held-out set")
    text = compare_markdown(a, b)
    held_out = "holdout_" if a.held_out else ""
    name = re.sub(
        r"[^A-Za-z0-9._-]",
        "-",
        f"{datetime.now(UTC):%Y-%m-%d}_compare_{held_out}{a.prompt_version}_vs_{b.prompt_version}",
    )
    args.out.mkdir(parents=True, exist_ok=True)
    path = args.out / f"{name}.md"
    path.write_text(text, encoding="utf-8")
    print(text)
    print(f"Written to {path}")


if __name__ == "__main__":
    main()
