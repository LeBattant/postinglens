"""The eval report: a Markdown page for people, and the raw attempts as JSON for later comparison
(step 2.8 compares two reports without paying for the runs again)."""

from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
from statistics import fmean
from typing import Any

from app.services.requirements import PostingRequirements
from app.services.skills import normalize_key
from eval.gold import GoldCase
from eval.metrics import (
    LIST_FIELDS,
    SCALAR_FIELDS,
    CaseScore,
    Spread,
    accuracy,
    micro_prf,
    score_case,
    spread,
)
from eval.runner import Attempt

MAX_SHOWN = 120  # characters of a value in the error list


@dataclass(frozen=True, slots=True)
class CallTotals:
    """From llm_calls: every API attempt, retries and embeddings included."""

    calls: int
    errors: int
    cost_usd: Decimal


@dataclass(frozen=True, slots=True)
class EvalRun:
    prompt_version: str
    model: str  # as requested; the models the API reported are in the attempts
    runs: int
    cases: Sequence[GoldCase]
    attempts: Sequence[Attempt]
    started_at: datetime
    seconds: float  # wall time
    commit: str | None = None
    dirty: bool = False
    totals: CallTotals | None = None
    replayed_from: str | None = None  # a recording (eval/fixtures): no model was called

    @property
    def unreviewed(self) -> int:
        return sum(not c.reviewed for c in self.cases)

    @property
    def held_out(self) -> bool:
        return any(c.held_out for c in self.cases)


@dataclass(frozen=True, slots=True)
class FieldSummary:
    field: str
    score: Spread  # accuracy for single values, F1 for lists
    precision: float | None = None  # means over the runs; lists only
    recall: float | None = None


class Scores:
    """Every attempt scored once, looked up by case and run."""

    def __init__(self, run: EvalRun) -> None:
        self.run = run
        gold = {c.id: c for c in run.cases}
        self.by_key: dict[tuple[str, int], CaseScore] = {
            (a.case_id, a.run): score_case(gold[a.case_id].expected, a.got) for a in run.attempts
        }
        self.run_numbers = sorted({a.run for a in run.attempts})

    def per_run(
        self, cases: Sequence[GoldCase], metric: Callable[[list[CaseScore]], float]
    ) -> Spread:
        values = [
            metric([self.by_key[(c.id, r)] for c in cases if (c.id, r) in self.by_key])
            for r in self.run_numbers
        ]
        return spread(values)

    def fields(self) -> list[FieldSummary]:
        cases = self.run.cases
        out = [FieldSummary(f, self.per_run(cases, _field_accuracy(f))) for f in SCALAR_FIELDS]
        for f in LIST_FIELDS:
            prf = [
                micro_prf(
                    self.by_key[(c.id, r)].lists[f] for c in cases if (c.id, r) in self.by_key
                )
                for r in self.run_numbers
            ]
            out.append(
                FieldSummary(
                    f,
                    spread([p.f1 for p in prf]),
                    precision=fmean(p.precision for p in prf),
                    recall=fmean(p.recall for p in prf),
                )
            )
        return out


def render_markdown(run: EvalRun) -> str:
    scores = Scores(run)
    attempts = run.attempts
    failed = [a for a in attempts if a.got is None]
    answered = [a for a in attempts if a.got is not None]
    models = sorted({a.model for a in attempts if a.model})
    lines = [
        f"# Extraction eval: `{run.prompt_version}` on `{run.model}`",
        "",
        f"{run.started_at:%Y-%m-%d %H:%M} UTC · commit `{run.commit or 'unknown'}`"
        + (" with uncommitted changes" if run.dirty else ""),
        "",
    ]
    if run.replayed_from:
        lines += [
            f"> **Replayed from `{run.replayed_from}`:** recorded answers, no model was called. "
            "A check of the eval pipeline, not a measurement of the model.",
            "",
        ]
    if run.held_out:
        lines += [
            "> **Held-out set:** postings no prompt was written from (eval/LABELLING.md). Compare "
            "prompts on it; its scores are not comparable with the gold set's.",
            "",
        ]
    if run.unreviewed:
        lines += [
            f"> **Includes {run.unreviewed} unreviewed case(s).** Not for publishing: the labels "
            "have not been checked by a person (eval/LABELLING.md).",
            "",
        ]
    lines += [
        "| | |",
        "|---|---|",
        f"| Cases x runs | {len(run.cases)} x {run.runs} = {len(attempts)} extractions |",
        f"| Failed extractions | {len(failed)} |",
        f"| Answers repaired after a validation error | {sum(a.repaired for a in attempts)} |",
        f"| Time per extraction | {_mean([a.seconds for a in attempts]):.1f} s mean "
        f"(wall time {run.seconds / 60:.1f} min) |",
        f"| Tool calls per extraction | {_mean([a.tool_calls for a in answered]):.1f} mean |",
        f"| Models reported by the API | {', '.join(f'`{m}`' for m in models) or 'none'} |",
    ]
    if run.totals:
        t = run.totals
        lines.append(
            f"| API calls (from llm_calls) | {t.calls}, {t.errors} failed, ${t.cost_usd:.4f} |"
        )
    lines += ["", *_fields_table(scores), "", *_tags_table(scores), "", *_errors(scores)]
    lines += ["", *_how_to_read(run.runs)]
    return "\n".join(lines) + "\n"


def summary(run: EvalRun) -> str:
    """The fields table, for the terminal."""
    return "\n".join(_fields_table(Scores(run))[2:])


def to_json(run: EvalRun) -> dict[str, Any]:
    return {
        "prompt_version": run.prompt_version,
        "model": run.model,
        "runs": run.runs,
        "started_at": run.started_at.isoformat(),
        "seconds": round(run.seconds, 1),
        "commit": run.commit,
        "dirty": run.dirty,
        "replayed_from": run.replayed_from,
        "cases": [{"id": c.id, "reviewed": c.reviewed} for c in run.cases],
        "totals": None
        if run.totals is None
        else {
            "calls": run.totals.calls,
            "errors": run.totals.errors,
            "cost_usd": str(run.totals.cost_usd),
        },
        "attempts": [
            {
                "case_id": a.case_id,
                "run": a.run,
                "got": a.got.model_dump(mode="json") if a.got else None,
                "error": a.error,
                "seconds": round(a.seconds, 2),
                "model": a.model,
                "repaired": a.repaired,
                "model_calls": a.model_calls,
                "tool_calls": a.tool_calls,
            }
            for a in run.attempts
        ],
    }


def restrict_run(run: EvalRun, ids: set[str]) -> EvalRun:
    """The same run with only the given cases."""
    return replace(
        run,
        cases=[c for c in run.cases if c.id in ids],
        attempts=[a for a in run.attempts if a.case_id in ids],
    )


def from_json(data: dict[str, Any], gold: Sequence[GoldCase]) -> EvalRun:
    """A saved run, scored against the given gold cases: the current labels, not the ones at the
    time of the run, so two runs are always compared on the same labels."""
    by_id = {c.id: c for c in gold}
    ids = [c["id"] for c in data["cases"]]
    missing = [i for i in ids if i not in by_id]
    if missing:
        raise ValueError(f"cases no longer in the gold set: {', '.join(missing)}")
    totals = data["totals"]
    return EvalRun(
        prompt_version=data["prompt_version"],
        model=data["model"],
        runs=data["runs"],
        cases=[by_id[i] for i in ids],
        attempts=[
            Attempt(
                case_id=a["case_id"],
                run=a["run"],
                got=None if a["got"] is None else PostingRequirements.model_validate(a["got"]),
                seconds=a["seconds"],
                error=a["error"],
                model=a["model"],
                repaired=a["repaired"],
                model_calls=a["model_calls"],
                tool_calls=a["tool_calls"],
            )
            for a in data["attempts"]
        ],
        started_at=datetime.fromisoformat(data["started_at"]),
        seconds=data["seconds"],
        commit=data["commit"],
        dirty=data["dirty"],
        totals=None
        if totals is None
        else CallTotals(totals["calls"], totals["errors"], Decimal(totals["cost_usd"])),
        replayed_from=data.get("replayed_from"),  # absent in reports from before 2.9
    )


# --- sections ------------------------------------------------------------------------------


def _fields_table(scores: Scores) -> list[str]:
    lines = [
        "## Fields",
        "",
        "| Field | Metric | Mean | Lowest - highest run | Precision | Recall |",
        "|---|---|---|---|---|---|",
    ]
    for s in scores.fields():
        metric = "accuracy" if s.precision is None else "F1"
        p = "" if s.precision is None else f"{s.precision:.2f}"
        r = "" if s.recall is None else f"{s.recall:.2f}"
        lines.append(
            f"| `{s.field}` | {metric} | **{s.score.mean:.2f}** | "
            f"{s.score.low:.2f} - {s.score.high:.2f} | {p} | {r} |"
        )
    return lines


def _tags_table(scores: Scores) -> list[str]:
    lines = [
        "## By kind of case",
        "",
        "Means over the runs. Single values: accuracy over all eight single-value fields.",
        "",
        "| Kind | Cases | Single values | Required skills F1 | Nice-to-have F1 | Languages F1 |",
        "|---|---|---|---|---|---|",
    ]
    tags = sorted({t for c in scores.run.cases for t in c.tags})
    for tag in tags:
        cases = [c for c in scores.run.cases if tag in c.tags]

        def f1(field: str) -> Callable[[list[CaseScore]], float]:
            return lambda s: micro_prf(x.lists[field] for x in s).f1

        single = scores.per_run(cases, lambda s: accuracy(v for x in s for v in x.scalars.values()))
        lines.append(
            f"| {tag} | {len(cases)} | {single.mean:.2f} | "
            f"{scores.per_run(cases, f1('required_skills')).mean:.2f} | "
            f"{scores.per_run(cases, f1('nice_to_have_skills')).mean:.2f} | "
            f"{scores.per_run(cases, f1('languages')).mean:.2f} |"
        )
    return lines


def _errors(scores: Scores) -> list[str]:
    lines = ["## Errors by case", ""]
    if scores.run.held_out:
        # Reading them and fixing the prompt would turn the set into a second tuning set.
        return [*lines, "Left out on purpose: the held-out set is not for writing prompts."]
    clean = []
    for case in scores.run.cases:
        attempts = [a for a in scores.run.attempts if a.case_id == case.id]
        ok = [a for a in attempts if a.got is not None]
        found = [*_failures(attempts), *_field_errors(scores, case, ok)]
        if not found:
            clean.append(case.id)
            continue
        lines += [f"### {case.id} {case.name}", "", f"Kinds: {', '.join(case.tags)}", ""]
        lines += [*found, ""]
    if clean:
        lines.append(f"No errors in any run: {', '.join(clean)}.")
    return lines


def _failures(attempts: Sequence[Attempt]) -> list[str]:
    return [f"- Run {a.run} failed: {_short(a.error or '')}" for a in attempts if a.got is None]


def _field_errors(scores: Scores, case: GoldCase, ok: Sequence[Attempt]) -> list[str]:
    n = len(ok)
    lines = []
    results = [scores.by_key[(case.id, a.run)] for a in ok]
    for field in SCALAR_FIELDS:
        wrong = [r.scalars[field] for r in results if not r.scalars[field].correct]
        if wrong:
            got = Counter(w.got for w in wrong)
            shown = "; ".join(f'"{_short(v)}" ({k}x)' for v, k in got.most_common())
            lines.append(
                f"- `{field}`: wrong in {len(wrong)} of {n} runs. "
                f'Expected "{_short(wrong[0].expected)}", got {shown}'
            )
    for field in LIST_FIELDS:
        if field == "all_skills":
            continue
        missing = _count(m for r in results for m in r.lists[field].missing)
        extra = _count(e for r in results for e in r.lists[field].extra)
        parts = []
        if missing:
            parts.append("missing " + ", ".join(f'"{v}" ({k}/{n})' for v, k in missing))
        if extra:
            parts.append("extra " + ", ".join(f'"{v}" ({k}/{n})' for v, k in extra))
        if parts:
            lines.append(f"- `{field}`: {'; '.join(parts)}")
    return lines


def _how_to_read(runs: int) -> list[str]:
    return [
        "## How to read this",
        "",
        f"- Every case was extracted {runs} time(s); the same input can give a different answer "
        "(finding F8). Scores are the mean over the runs, with the worst and best run.",
        "- Single values are an exact match, ignoring case and spacing; `null` only matches "
        "`null`. `education` only has to agree on whether a degree is asked for, and which "
        "level (bachelor, master, PhD).",
        "- Lists are micro-averaged: matches, misses and extras are summed over all cases. A "
        "language matches only with the same level and the same required flag.",
        "- `all_skills` ignores which list a skill is in. Where it is higher than the two lists, "
        "skills were found but filed in the wrong list (finding F3).",
        "- A failed extraction counts as wrong on every field. Errors by case leave failed runs "
        "out, so their counts are out of the runs that returned an answer.",
        "- The labels follow eval/LABELLING.md. Cases are synthetic, drafted with Claude and "
        "reviewed by a person.",
    ]


def _count(values: Iterable[str]) -> list[tuple[str, int]]:
    """How often each value occurs, most frequent first. Spellings that differ only in case or
    spacing ("Data pipelines", "data pipelines") are one value, shown as first seen."""
    counts: Counter[str] = Counter()
    shown: dict[str, str] = {}
    for value in values:
        key = normalize_key(value)
        shown.setdefault(key, value)
        counts[key] += 1
    return [(shown[key], k) for key, k in counts.most_common()]


def _field_accuracy(field: str) -> Callable[[list[CaseScore]], float]:
    return lambda scores: accuracy(s.scalars[field] for s in scores)


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= MAX_SHOWN else text[: MAX_SHOWN - 1] + "…"


def _mean(values: Sequence[float]) -> float:
    return fmean(values) if values else 0.0
