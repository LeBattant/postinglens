"""Explain the judge set's matches and grade the explanations with the judge (step 2.6).

    make judge                                     explain and judge all 20 pairs
    make judge args="--limit 3"                    a cheap check
    make judge args="--set holdout"                the 20 pairs no prompt was written from
    make judge args="--explain-prompt explain_v2"  another explanation prompt
    make judge args="--from eval/reports/X.json"   re-judge saved explanations (no explainer calls)
    make judge args="--judge-model gpt-5.1"        another judge model

Needs OPENAI_API_KEY and the database (make up migrate seed). Prints the estimated cost and asks
first. Writes eval/reports/<date>_<explain prompt>_<judge prompt>_<judge model>.md and .json.

Scores are computed in code from the gold labels and the profiles in eval/judge_data, so only the
explanation and the verdict cost anything. Each pair's profile is stored for the explainer's
get_profile_section tool and rolled back afterwards.
"""

import argparse
import json
import sys
import time
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.models import Profile, User
from app.db.session import get_sessionmaker
from app.llm.client import LLMClient, build_llm_client
from app.llm.errors import LLMError
from app.llm.pricing import estimate_cost, find_price
from app.llm.prompts import load_prompt
from app.llm.structured import InvalidOutputError
from app.llm.tools import ToolContext
from app.llm.types import Usage
from app.services.candidate_profile import CandidateProfile
from app.services.matches import DEFAULT_PROMPT as DEFAULT_EXPLAIN_PROMPT
from app.services.matches import explain_match, match_data
from app.services.matching import MatchScores, score_match
from app.services.profiles import normalize_profile
from app.services.requirements import PostingRequirements
from eval.judge import DEFAULT_JUDGE_PROMPT, judge_explanation, judge_message
from eval.judge_report import (
    JudgedItem,
    JudgeRun,
    items_from_json,
    render_markdown,
    summary,
    to_json,
)
from eval.judge_set import (
    HOLDOUT_PAIRS_FILE,
    PAIRS_FILE,
    TODAY,
    JudgePair,
    load_pairs,
    load_profiles,
    postings,
)
from eval.run_eval import REPORTS_DIR, call_totals, confirm, get_eval_user, git_state, report_paths
from eval.runner import run_parallel
from scripts._checks import require_database, require_skill_aliases

DEFAULT_JUDGE_MODEL = "gpt-6.2-sol"  # larger than the explainer's gpt-5.4-mini (ADR-032)
MAX_WORKERS = 8
SETS = {"tuning": PAIRS_FILE, "holdout": HOLDOUT_PAIRS_FILE}

# For the estimate, rounded up like the extraction eval's: the explainer makes up to two calls
# (a profile lookup, then the answer); the judge one, with more reasoning.
EXPLAIN_CALLS = 2
SCHEMA_TOKENS_PER_CALL = 500
EXPLAIN_OUTPUT_TOKENS = 700
JUDGE_OUTPUT_TOKENS = 1200


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="make judge args=...", description=__doc__.split("\n")[0])
    parser.add_argument(
        "--set",
        dest="pair_set",
        choices=sorted(SETS),
        default="tuning",
        help="holdout: the pairs no prompt was written from",
    )
    parser.add_argument("--judge-model", default=DEFAULT_JUDGE_MODEL)
    parser.add_argument("--judge-prompt", default=DEFAULT_JUDGE_PROMPT, type=_prompt("judge_"))
    parser.add_argument(
        "--explain-prompt", default=DEFAULT_EXPLAIN_PROMPT, type=_prompt("explain_")
    )
    parser.add_argument(
        "--from",
        dest="explanations_from",
        type=Path,
        help="a saved judge run: re-judge its explanations instead of writing new ones",
    )
    parser.add_argument("--limit", type=_positive, help="only the first N pairs")
    parser.add_argument("--workers", type=_positive, default=4)
    parser.add_argument("--yes", action="store_true", help="do not ask before spending")
    parser.add_argument("--out", type=Path, default=REPORTS_DIR, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.workers > MAX_WORKERS:
        parser.error(f"--workers: at most {MAX_WORKERS}")
    return args


def estimate_judge_cost(
    *,
    explainer_model: str,
    judge_model: str,
    explain_prompt: str,
    judge_prompt: str,
    inputs: Sequence[tuple[PostingRequirements, MatchScores, CandidateProfile]],
    explain: bool,
) -> Decimal | None:
    """Rough upper estimate in USD; None when a model has no price in app/llm/pricing.py."""
    if find_price(judge_model) is None or (explain and find_price(explainer_model) is None):
        return None
    total = Decimal(0)
    for requirements, scores, profile in inputs:
        if explain:
            data = len(match_data(requirements, scores))
            total += estimate_cost(
                explainer_model,
                Usage(
                    input_tokens=EXPLAIN_CALLS
                    * ((len(explain_prompt) + data) // 4 + SCHEMA_TOKENS_PER_CALL),
                    output_tokens=EXPLAIN_OUTPUT_TOKENS,
                ),
            )
        message = judge_message(requirements, scores, profile, "x" * 1000)
        total += estimate_cost(
            judge_model,
            Usage(
                input_tokens=(len(judge_prompt) + len(message)) // 4 + SCHEMA_TOKENS_PER_CALL,
                output_tokens=JUDGE_OUTPUT_TOKENS,
            ),
        )
    return total


def make_worker(
    session_factory: Callable[[], Session],
    *,
    explainer: LLMClient,
    judge: LLMClient,
    user_id: uuid.UUID,
    explain_prompt: str,
    judge_prompt: str,
    profiles: dict[str, CandidateProfile],
    requirements: dict[str, PostingRequirements],
    saved: dict[str, JudgedItem] | None = None,
) -> Callable[[JudgePair], JudgedItem]:
    """One session per pair. With `saved`, the pair's saved explanation and scores are judged
    again and the explainer is not called."""

    def work(pair: JudgePair) -> JudgedItem:
        start = time.perf_counter()
        posting, profile = requirements[pair.posting], profiles[pair.profile]
        with session_factory() as db:
            user = db.get(User, user_id)
            if user is None:  # pragma: no cover - created by main() before any pair
                raise RuntimeError(f"eval user {user_id} not found")
            try:
                if saved is None:
                    row = Profile(
                        user_id=user.id,
                        name=f"judge set: {pair.profile}",
                        data=normalize_profile(db, profile).model_dump(mode="json"),
                    )
                    db.add(row)
                    db.flush()  # never committed: rolled back below
                    scores = score_match(posting, profile, today=TODAY)
                    try:
                        explained = explain_match(
                            ToolContext(db=db, user=user, llm=explainer, profile_id=row.id),
                            posting,
                            scores,
                            prompt_version=explain_prompt,
                        )
                    except LLMError as exc:
                        return JudgedItem(
                            pair, scores, None, None, None, None,
                            time.perf_counter() - start, error=f"explainer: {_reason(exc)}",
                        )  # fmt: skip
                    explanation: str = explained.explanation
                    explainer_model: str | None = explained.model
                else:
                    old = saved[pair.id]
                    scores, explainer_model = old.scores, old.explainer_model
                    if old.explanation is None:  # the explainer failed in the saved run
                        return JudgedItem(
                            pair, scores, None, None, None, None,
                            time.perf_counter() - start, error=old.error,
                        )  # fmt: skip
                    explanation = old.explanation
                try:
                    judged = judge_explanation(
                        ToolContext(db=db, user=user, llm=judge),
                        posting,
                        scores,
                        profile,
                        explanation,
                        prompt_version=judge_prompt,
                    )
                except LLMError as exc:
                    return JudgedItem(
                        pair, scores, explanation, explainer_model, None, None,
                        time.perf_counter() - start, error=f"judge: {_reason(exc)}",
                    )  # fmt: skip
            finally:
                db.rollback()
        return JudgedItem(
            pair,
            scores,
            explanation,
            explainer_model,
            judged.verdict,
            judged.model,
            time.perf_counter() - start,
        )

    return work


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    configure_logging("WARNING")
    pairs = load_pairs(SETS[args.pair_set])
    saved: dict[str, JudgedItem] | None = None
    if args.explanations_from:
        data = json.loads(args.explanations_from.read_text(encoding="utf-8"))
        saved = {i.pair.id: i for i in items_from_json(data)}
        pairs = [p for path in SETS.values() for p in load_pairs(path) if p.id in saved]
        args.explain_prompt = data["explain_prompt"]  # what wrote them, not today's default
    pairs = pairs[: args.limit] if args.limit else pairs
    if not pairs:
        sys.exit("No pairs to judge.")
    profiles, requirements = load_profiles(), postings()

    require_database()  # before any API call
    require_skill_aliases()
    settings = get_settings()
    judge_settings = settings.model_copy(update={"openai_chat_model": args.judge_model})
    try:
        explainer, judge = build_llm_client(settings), build_llm_client(judge_settings)
    except LLMError:
        sys.exit("OPENAI_API_KEY is not set. Add it to .env (see .env.example) and run again.")

    explain_prompt, judge_prompt = load_prompt(args.explain_prompt), load_prompt(args.judge_prompt)
    inputs = [
        (
            requirements[p.posting],
            saved[p.id].scores
            if saved
            else score_match(requirements[p.posting], profiles[p.profile], today=TODAY),
            profiles[p.profile],
        )
        for p in pairs
    ]
    cost = estimate_judge_cost(
        explainer_model=settings.openai_chat_model,
        judge_model=args.judge_model,
        explain_prompt=explain_prompt.text,
        judge_prompt=judge_prompt.text,
        inputs=inputs,
        explain=saved is None,
    )
    print(
        f"{len(pairs)} pair(s){', held out' if pairs[0].held_out else ''}: "
        + (
            f"re-judging the explanations in {args.explanations_from}"
            if saved
            else f"explained by {explain_prompt.version} on {settings.openai_chat_model}"
        )
        + f", judged by {judge_prompt.version} on {args.judge_model}"
    )
    print(
        f"Estimated cost: about ${cost:.2f}"
        if cost is not None
        else "Estimated cost: unknown, a model has no price in app/llm/pricing.py"
    )
    if not (args.yes or confirm("Call the API?")):
        sys.exit("Cancelled. Nothing was sent.")

    sessions = get_sessionmaker()
    with sessions() as db:
        user_id = get_eval_user(db)
        since = db.scalar(select(text("clock_timestamp()")))
    started_at = datetime.now(UTC)
    start = time.perf_counter()
    done = 0

    def progress(item: JudgedItem) -> None:
        nonlocal done
        done += 1
        v = item.verdict
        status = (
            f"faithfulness {v.faithfulness.score}, usefulness {v.usefulness.score}"
            if v
            else f"FAILED: {item.error}"
        )
        print(f"[{done:>2}/{len(pairs)}] {item.pair.id}: {status} ({item.seconds:.1f} s)")

    worker = make_worker(
        sessions,
        explainer=explainer,
        judge=judge,
        user_id=user_id,
        explain_prompt=explain_prompt.version,
        judge_prompt=judge_prompt.version,
        profiles=profiles,
        requirements=requirements,
        saved=saved,
    )
    items = sorted(
        run_parallel(pairs, worker, workers=args.workers, on_done=progress),
        key=lambda i: i.pair.id,
    )
    with sessions() as db:
        totals = call_totals(db, user_id, since)
    commit, dirty = git_state()
    run = JudgeRun(
        explain_prompt=explain_prompt.version,
        judge_prompt=judge_prompt.version,
        judge_model=args.judge_model,
        items=items,
        started_at=started_at,
        seconds=time.perf_counter() - start,
        commit=commit,
        dirty=dirty,
        totals=totals,
        explanations_from=str(args.explanations_from) if args.explanations_from else None,
    )
    args.out.mkdir(parents=True, exist_ok=True)
    # "judge_v2" already says it is a judge run: <date>_explain_v2_judge_v2_<model>.md
    name = f"{'holdout_' if run.held_out else ''}{run.explain_prompt}_{run.judge_prompt}"
    md_path, json_path = report_paths(args.out, started_at, name, args.judge_model)
    md_path.write_text(render_markdown(run), encoding="utf-8")
    json_path.write_text(
        json.dumps(to_json(run), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"\n{summary(run)}\nCost: ${totals.cost_usd:.4f} ({totals.calls} API calls)")
    print(f"Report: {md_path}\nResults: {json_path}")


def _reason(exc: LLMError) -> str:
    if isinstance(exc, InvalidOutputError):
        return f"invalid output: {exc.errors}"
    return exc.detail or type(exc).__name__


def _prompt(prefix: str) -> Callable[[str], str]:
    def check(version: str) -> str:
        if not version.startswith(prefix):
            raise argparse.ArgumentTypeError(f"must be a {prefix}… prompt")
        try:
            load_prompt(version)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(str(exc)) from exc
        return version

    return check


def _positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


if __name__ == "__main__":
    main()
