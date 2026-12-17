"""The judge run's results: one item per pair, a Markdown report, and JSON for re-judging and for
the calibration against human grades (step 2.7)."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from statistics import fmean
from typing import Any

from app.services.matching import MatchScores
from eval.explanation_checks import FinalGrades, Finding, check, final_grades
from eval.judge import JudgeVerdict, Problem
from eval.judge_set import JudgePair
from eval.report import CallTotals


@dataclass(frozen=True, slots=True)
class JudgedItem:
    pair: JudgePair
    scores: MatchScores
    explanation: str | None  # None: the explainer failed
    explainer_model: str | None
    verdict: JudgeVerdict | None  # None: no explanation, or the judge failed
    judge_model: str | None
    seconds: float
    error: str | None = None


@dataclass(frozen=True, slots=True)
class JudgeRun:
    explain_prompt: str
    judge_prompt: str
    judge_model: str
    items: Sequence[JudgedItem]
    started_at: datetime
    seconds: float
    commit: str | None = None
    dirty: bool = False
    totals: CallTotals | None = None
    explanations_from: str | None = None  # a saved run whose explanations were re-judged

    @property
    def held_out(self) -> bool:
        return any(i.pair.held_out for i in self.items)


def render_markdown(run: JudgeRun) -> str:
    judged = [i for i in run.items if i.verdict is not None]
    failed = [i for i in run.items if i.verdict is None]
    explainers = sorted({i.explainer_model for i in run.items if i.explainer_model})
    lines = [
        f"# Judge run: `{run.explain_prompt}` graded by `{run.judge_prompt}` "
        f"on `{run.judge_model}`",
        "",
        f"{run.started_at:%Y-%m-%d %H:%M} UTC · commit `{run.commit or 'unknown'}`"
        + (" with uncommitted changes" if run.dirty else ""),
        "",
        "| | |",
        "|---|---|",
        f"| Pairs | {len(run.items)} ({len(failed)} without a verdict) |",
        f"| Explainer models | {', '.join(f'`{m}`' for m in explainers) or 'none'} |",
    ]
    if run.explanations_from:
        lines.append(f"| Explanations | re-judged from `{run.explanations_from}` |")
    if run.totals:
        t = run.totals
        lines.append(f"| API calls | {t.calls}, {t.errors} failed, ${t.cost_usd:.4f} |")
    lines += ["", "## Grades", ""]
    if judged:
        lines += _grades(judged)
    else:
        lines.append("No verdicts.")
    lines += ["", "## Problems found", "", *_problems(judged), ""]
    if run.held_out:
        lines += ["## By pair", "", "Left out on purpose: no prompt is written from these pairs."]
        return "\n".join(lines) + "\n"
    lines += ["## By pair", ""]
    lines += [
        "Grades are the judge's; an arrow shows where a check in code lowered one (ADR-020).",
        "",
        "| Pair | Posting | Profile | Overall | Faithfulness | Usefulness | Problems |",
        "|---|---|---|---|---|---|---|",
    ]
    for i in run.items:
        v, f = i.verdict, final(i)
        if v is None or f is None:
            lines.append(
                f"| {i.pair.id} | {i.pair.posting} | {i.pair.profile} | {i.scores.overall} | "
                f"- | - | {i.error or ''} |"
            )
            continue
        code = {x.problem for x in findings(i)} - set(v.problems)
        problems = [*v.problems, *(f"{p} (code)" for p in f.problems if p in code)]
        lines.append(
            f"| {i.pair.id} | {i.pair.posting} | {i.pair.profile} | {i.scores.overall} | "
            f"{_arrow(v.faithfulness.score, f.faithfulness)} | "
            f"{_arrow(v.usefulness.score, f.usefulness)} | {', '.join(problems)} |"
        )
    lines += ["", "## Explanations and reasons", ""]
    for i in run.items:
        lines += [f"### {i.pair.id}: {i.pair.note}", ""]
        lines.append(
            f"Posting {i.pair.posting}, profile `{i.pair.profile}`, overall {i.scores.overall}."
        )
        lines += ["", f"> {i.explanation}" if i.explanation else f"No explanation: {i.error}", ""]
        if i.verdict:
            v = i.verdict
            lines += [
                f"- **Faithfulness {v.faithfulness.score}:** {v.faithfulness.reasons}",
                f"- **Usefulness {v.usefulness.score}:** {v.usefulness.reasons}",
            ]
            found = findings(i)
            if found:
                lines.append(
                    "- **Checks in code:** "
                    + "; ".join(f"`{x.problem}` ({x.evidence})" for x in found)
                )
            lines.append("")
        elif i.explanation:
            lines += [f"Not judged: {i.error}", ""]
    return "\n".join(lines).rstrip() + "\n"


def summary(run: JudgeRun) -> str:
    """The grades and the problems, for the terminal."""
    judged = [i for i in run.items if i.verdict is not None]
    if not judged:
        return "No verdicts."
    return "\n".join([*_grades(judged), "", "Problems found:", *_problems(judged)])


def to_json(run: JudgeRun) -> dict[str, Any]:
    return {
        "explain_prompt": run.explain_prompt,
        "judge_prompt": run.judge_prompt,
        "judge_model": run.judge_model,
        "started_at": run.started_at.isoformat(),
        "seconds": round(run.seconds, 1),
        "commit": run.commit,
        "dirty": run.dirty,
        "explanations_from": run.explanations_from,
        "totals": None
        if run.totals is None
        else {
            "calls": run.totals.calls,
            "errors": run.totals.errors,
            "cost_usd": str(run.totals.cost_usd),
        },
        "items": [
            {
                "pair": i.pair.model_dump(),
                "scores": i.scores.model_dump(mode="json"),
                "explanation": i.explanation,
                "explainer_model": i.explainer_model,
                "verdict": i.verdict.model_dump(mode="json") if i.verdict else None,
                "judge_model": i.judge_model,
                "seconds": round(i.seconds, 2),
                "error": i.error,
            }
            for i in run.items
        ],
    }


def items_from_json(data: dict[str, Any]) -> list[JudgedItem]:
    return [
        JudgedItem(
            pair=JudgePair.model_validate(i["pair"]),
            scores=MatchScores.model_validate(i["scores"]),
            explanation=i["explanation"],
            explainer_model=i["explainer_model"],
            verdict=None if i["verdict"] is None else JudgeVerdict.model_validate(i["verdict"]),
            judge_model=i["judge_model"],
            seconds=i["seconds"],
            error=i["error"],
        )
        for i in data["items"]
    ]


def findings(item: JudgedItem) -> list[Finding]:
    return check(item.explanation, item.scores) if item.explanation else []


def final(item: JudgedItem) -> FinalGrades | None:
    """The judge's grades, capped where a check in code proves a rubric violation."""
    if item.verdict is None:
        return None
    return final_grades(item.verdict, findings(item))


def _arrow(judge: int, final: int) -> str:
    return str(judge) if judge == final else f"{judge} → {final}"


def _grades(judged: Sequence[JudgedItem]) -> list[str]:
    lines = [
        "Final: the judge's grade, lowered to its rubric's cap where a check in code proves a "
        "violation (ADR-020). The counts are of final grades.",
        "",
        "| Rubric | Judge mean | Final mean | 1 | 2 | 3 | 4 | 5 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for rubric in ("faithfulness", "usefulness"):
        judge = [getattr(i.verdict, rubric).score for i in judged]
        finals = [getattr(final(i), rubric) for i in judged]
        counts = Counter(finals)
        cells = " | ".join(str(counts.get(n, 0)) for n in range(1, 6))
        lines.append(f"| {rubric} | {fmean(judge):.2f} | **{fmean(finals):.2f}** | {cells} |")
    return lines


def _problems(judged: Sequence[JudgedItem]) -> list[str]:
    by_judge = Counter(p for i in judged if i.verdict for p in i.verdict.problems)
    by_code = Counter(x.problem for i in judged for x in findings(i))
    both = Counter(p for i in judged if (f := final(i)) for p in f.problems)
    if not both:
        return ["None."]
    lines = ["| Problem | Judge | Checks in code | Either |", "|---|---|---|---|"]
    for problem in Problem:
        if both[problem]:
            lines.append(
                f"| `{problem}` | {by_judge[problem]} | "
                f"{by_code[problem] if problem in CHECKED else '-'} | "
                f"{both[problem]} of {len(judged)} |"
            )
    return lines


# The problems the code can check; for the others "-" means "not checked", not "none found".
CHECKED = frozenset({Problem.INTERNAL_TERMS, Problem.VERDICT_MISMATCH, Problem.TOO_LONG})
