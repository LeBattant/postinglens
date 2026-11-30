"""The judge run's results: one item per pair, a Markdown report, and JSON for re-judging and for
the calibration against human grades (step 2.7)."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from statistics import fmean
from typing import Any

from app.services.matching import MatchScores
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
    lines += ["", "## Problems found", "", *_problems(judged), "", "## By pair", ""]
    lines += [
        "| Pair | Posting | Profile | Overall | Faithfulness | Usefulness | Problems |",
        "|---|---|---|---|---|---|---|",
    ]
    for i in run.items:
        v = i.verdict
        lines.append(
            f"| {i.pair.id} | {i.pair.posting} | {i.pair.profile} | {i.scores.overall} | "
            f"{v.faithfulness.score if v else '-'} | {v.usefulness.score if v else '-'} | "
            f"{', '.join(v.problems) if v and v.problems else ('' if v else i.error or '')} |"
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
                "",
            ]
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


def _grades(judged: Sequence[JudgedItem]) -> list[str]:
    lines = ["| Rubric | Mean | 1 | 2 | 3 | 4 | 5 |", "|---|---|---|---|---|---|---|"]
    for rubric in ("faithfulness", "usefulness"):
        scores = [getattr(i.verdict, rubric).score for i in judged]
        counts = Counter(scores)
        cells = " | ".join(str(counts.get(n, 0)) for n in range(1, 6))
        lines.append(f"| {rubric} | **{fmean(scores):.2f}** | {cells} |")
    return lines


def _problems(judged: Sequence[JudgedItem]) -> list[str]:
    counts = Counter(p for i in judged if i.verdict for p in i.verdict.problems)
    if not counts:
        return ["None."]
    lines = ["| Problem | Explanations |", "|---|---|"]
    for problem in Problem:
        if counts[problem]:
            lines.append(f"| `{problem}` | {counts[problem]} of {len(judged)} |")
    return lines
