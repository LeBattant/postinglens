"""Score the extractor against the gold dataset (eval/gold, rules in eval/LABELLING.md).

    make eval                                       every reviewed case, 3 runs, default prompt
    make eval args="--runs 1 --limit 3"             a cheap check
    make eval args="--prompt-version extract_v1"    another prompt
    make eval args="--model gpt-5-nano"             another model
    make eval args="--set holdout"                  the held-out set (eval/holdout)

Needs OPENAI_API_KEY and the database (make up migrate seed). Prints the estimated cost and asks
before calling the API. Writes eval/reports/<date>_<prompt>_<model>.md, and a .json file with
every answer so reports can be compared later without paying for the runs again.

The extractions run as the user "eval", who has no postings: search_similar_postings finds
nothing, so the eval measures the prompt and model, not what a user happened to upload before.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.models import LLMCall, LLMCallStatus, User
from app.db.session import get_sessionmaker
from app.llm.client import LLMClient, build_llm_client
from app.llm.errors import LLMError
from app.llm.pricing import estimate_cost, find_price
from app.llm.prompts import load_prompt
from app.llm.tools import ToolContext
from app.llm.types import Usage
from app.services.extraction import DEFAULT_PROMPT, ExtractionResult, extract_requirements
from eval.gold import GOLD_DIR, HOLDOUT_DIR, GoldCase, load_gold
from eval.replay import Recording, ReplayLLMClient, differences, field_means
from eval.report import CallTotals, EvalRun, Scores, render_markdown, summary, to_json
from eval.runner import Attempt, Extract, run_attempts
from scripts._checks import require_database, require_skill_aliases

EVAL_USER = "eval"
REPORTS_DIR = Path(__file__).resolve().parent / "reports"
SETS = {"gold": GOLD_DIR, "holdout": HOLDOUT_DIR}
MAX_WORKERS = 8  # each worker holds a database connection; the pool has 5 + 10 overflow

# For the cost estimate, from the llm_calls rows of the extraction demos (2026-11-27/28): two
# model calls per extraction (skill lookup, then the answer), each sending the prompt and the
# posting plus about 700 tokens of tool and output schemas, and about 650 output tokens in all.
# Rounded up: an estimate that is too low is the one that hurts.
SCHEMA_TOKENS_PER_CALL = 800
CALLS_PER_EXTRACTION = 2
OUTPUT_TOKENS_PER_EXTRACTION = 900


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="make eval args=...", description=__doc__.split("\n")[0])
    parser.add_argument("--prompt-version", default=DEFAULT_PROMPT, type=_extract_prompt)
    parser.add_argument("--model", help="chat model (default: OPENAI_CHAT_MODEL)")
    parser.add_argument(
        "--reasoning-effort",
        choices=["minimal", "low", "medium", "high", "none"],
        help='default: OPENAI_REASONING_EFFORT; "none" for models without reasoning',
    )
    parser.add_argument(
        "--set",
        dest="case_set",
        choices=SETS,
        default="gold",
        help="holdout: the postings no prompt was written from",
    )
    parser.add_argument("--runs", type=_positive, default=3, help="extractions per case")
    parser.add_argument("--limit", type=_positive, help="only the first N cases")
    parser.add_argument("--cases", type=_ids, help="only these cases, e.g. 003,008")
    parser.add_argument(
        "--include-unreviewed",
        action="store_true",
        help="also cases no person has checked yet (the report says so)",
    )
    parser.add_argument("--workers", type=_positive, default=4, help="extractions in parallel")
    parser.add_argument("--yes", action="store_true", help="do not ask before spending")
    parser.add_argument(
        "--replay",
        type=Path,
        help="replay a recording (eval/fixtures) instead of calling the model; fails if the "
        "scores differ from the recorded ones",
    )
    parser.add_argument("--out", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.workers > MAX_WORKERS:
        parser.error(f"--workers: at most {MAX_WORKERS}")
    return args


def select_cases(
    cases: Sequence[GoldCase],
    *,
    ids: Sequence[str] | None = None,
    limit: int | None = None,
    include_unreviewed: bool = False,
) -> list[GoldCase]:
    if ids is not None:
        unknown = set(ids) - {c.id for c in cases}
        if unknown:
            raise ValueError(f"unknown case(s): {', '.join(sorted(unknown))}")
    chosen = [
        c for c in cases if (ids is None or c.id in ids) and (c.reviewed or include_unreviewed)
    ]
    return chosen[:limit] if limit is not None else chosen


def estimate_eval_cost(
    model: str, prompt_text: str, cases: Sequence[GoldCase], runs: int
) -> Decimal | None:
    """Rough upper estimate in USD, or None when the model has no price in app/llm/pricing.py."""
    if find_price(model) is None:
        return None
    per_run = sum(
        (
            estimate_cost(
                model,
                Usage(
                    input_tokens=CALLS_PER_EXTRACTION
                    * ((len(prompt_text) + len(c.text)) // 4 + SCHEMA_TOKENS_PER_CALL),
                    output_tokens=OUTPUT_TOKENS_PER_EXTRACTION,
                ),
            )
            for c in cases
        ),
        Decimal(0),
    )
    return per_run * runs


def confirm(question: str, *, ask: Callable[[str], str] = input) -> bool:
    try:
        return ask(f"{question} [y/N] ").strip().lower() in {"y", "yes"}
    except EOFError:  # no terminal (a pipe, CI): never spend without an answer
        return False


def make_extractor(
    session_factory: Callable[[], Session], llm: LLMClient, user_id: uuid.UUID, prompt_version: str
) -> Extract:
    """One session per extraction, so extractions can run in parallel threads."""

    def extract(case: GoldCase) -> ExtractionResult:
        with session_factory() as db:
            user = db.get(User, user_id)
            if user is None:  # pragma: no cover - created by main() before any extraction
                raise RuntimeError(f"eval user {user_id} not found")
            try:
                return extract_requirements(
                    ToolContext(db=db, user=user, llm=llm), case.text, prompt_version=prompt_version
                )
            finally:
                db.rollback()  # the tools only read

    return extract


def get_eval_user(db: Session) -> uuid.UUID:
    user = db.scalar(select(User).where(User.name == EVAL_USER))
    if user is None:
        user = User(name=EVAL_USER)
        db.add(user)
        db.commit()  # committed: llm_calls rows reference this user
    return user.id


def call_totals(db: Session, user_id: uuid.UUID, since: datetime) -> CallTotals:
    calls, errors, cost = db.execute(
        select(
            func.count(),
            func.count().filter(LLMCall.status == LLMCallStatus.ERROR),
            func.coalesce(func.sum(LLMCall.cost_usd), 0),
        ).where(LLMCall.user_id == user_id, LLMCall.created_at >= since)
    ).one()
    return CallTotals(calls=calls, errors=errors, cost_usd=Decimal(cost))


def report_paths(out_dir: Path, started_at: datetime, prompt: str, model: str) -> tuple[Path, Path]:
    """<date>_<prompt>_<model>.md and .json; never overwrites an earlier report."""
    stem = re.sub(r"[^A-Za-z0-9._-]", "-", f"{started_at:%Y-%m-%d}_{prompt}_{model}")
    n = 1
    while True:
        name = stem if n == 1 else f"{stem}_{n}"
        md, raw = out_dir / f"{name}.md", out_dir / f"{name}.json"
        if not (md.exists() or raw.exists()):
            return md, raw
        n += 1


def git_state() -> tuple[str | None, bool]:
    """The commit the report was made from, and whether the code had uncommitted changes
    (earlier reports in eval/reports do not count)."""
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],  # noqa: S607 - git from PATH is intended
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", ".", ":(exclude)eval/reports"],  # noqa: S607
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return None, False
    return commit, bool(status.strip())


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    configure_logging("WARNING")
    try:
        cases = select_cases(
            load_gold(SETS[args.case_set]),
            ids=args.cases,
            limit=args.limit,
            include_unreviewed=args.include_unreviewed,
        )
    except ValueError as exc:
        sys.exit(str(exc))
    if not cases:
        sys.exit("No cases selected. Unreviewed cases need --include-unreviewed.")
    recording = None
    if args.replay:
        recording = Recording.model_validate_json(args.replay.read_text(encoding="utf-8"))
        gold = {c.id: c for c in load_gold()}
        unknown = sorted(set(recording.answers) - set(gold))
        if unknown:
            sys.exit(f"The recording has cases that are not in the gold set: {', '.join(unknown)}")
        cases = [gold[case_id] for case_id in recording.answers]

    require_database()  # before any API call
    require_skill_aliases()  # without them skill names are not canonical and scores drop
    if recording is not None:
        _replay(args, recording, cases)
        return
    settings = get_settings()
    update: dict[str, object] = {}
    if args.model:
        update["openai_chat_model"] = args.model
    if args.reasoning_effort:
        update["openai_reasoning_effort"] = (
            None if args.reasoning_effort == "none" else args.reasoning_effort
        )
    settings = settings.model_copy(update=update)
    try:
        llm = build_llm_client(settings)
    except LLMError:
        sys.exit("OPENAI_API_KEY is not set. Add it to .env (see .env.example) and run again.")

    model = settings.openai_chat_model
    prompt = load_prompt(args.prompt_version)
    extractions = len(cases) * args.runs
    cost = estimate_eval_cost(model, prompt.text, cases, args.runs)
    unreviewed = sum(not c.reviewed for c in cases)
    print(
        f"{len(cases)} case(s) x {args.runs} run(s) = {extractions} extractions with "
        f"{prompt.version} on {model} (reasoning effort: {settings.openai_reasoning_effort})"
        + (", held-out set" if args.case_set == "holdout" else "")
        + (f", {unreviewed} unreviewed" if unreviewed else "")
    )
    print(
        f"Estimated cost: about ${cost:.2f}"
        if cost is not None
        else f"Estimated cost: unknown, {model} has no price in app/llm/pricing.py"
    )
    if not (args.yes or confirm("Call the API?")):
        sys.exit("Cancelled. Nothing was sent.")
    run = execute(
        cases,
        args.runs,
        llm,
        prompt.version,
        model,
        workers=args.workers,
        out=args.out or REPORTS_DIR,
    )
    totals = run.totals or CallTotals(0, 0, Decimal(0))
    print(f"\n{summary(run)}\nCost: ${totals.cost_usd:.4f} ({totals.calls} API calls)")


def _replay(args: argparse.Namespace, recording: Recording, cases: list[GoldCase]) -> None:
    """The CI smoke test: the recorded answers through the real pipeline, no model, no cost.
    One worker, so each run of a case gets that run's recorded answer."""
    print(
        f"Replaying {args.replay} ({len(cases)} cases x {recording.runs} runs of "
        f"{recording.prompt_version} on {recording.model}): no model is called"
    )
    out = args.out or Path(tempfile.mkdtemp(prefix="eval-replay-"))
    run = execute(
        cases,
        recording.runs,
        ReplayLLMClient(recording, cases),
        recording.prompt_version,
        recording.model,
        workers=1,
        out=out,
        replayed_from=args.replay.as_posix(),
    )
    print(f"\n{summary(run)}")
    diffs = differences(recording.expected, field_means(Scores(run)))
    if diffs:
        sys.exit(
            "The replayed scores differ from the recorded ones:\n  "
            + "\n  ".join(diffs)
            + "\nA code change changed what the eval measures. If that is intended, re-record "
            "with `make eval-smoke-record` and say why in the commit."
        )
    print("Replay matches the recording.")


def execute(
    cases: Sequence[GoldCase],
    runs: int,
    llm: LLMClient,
    prompt_version: str,
    model: str,
    *,
    workers: int,
    out: Path,
    replayed_from: str | None = None,
) -> EvalRun:
    """Run, score and write the report. Shared by real runs and replays."""
    extractions = len(cases) * runs
    sessions = get_sessionmaker()
    with sessions() as db:
        user_id = get_eval_user(db)
        since = db.scalar(select(text("clock_timestamp()")))
    started_at = datetime.now(UTC)
    start = time.perf_counter()
    done = 0

    def progress(attempt: Attempt) -> None:
        nonlocal done
        done += 1
        status = "ok" if attempt.got else f"FAILED: {attempt.error}"
        print(
            f"[{done:>3}/{extractions}] {attempt.case_id} run {attempt.run}: {status} "
            f"({attempt.seconds:.1f} s)"
        )

    attempts = run_attempts(
        cases,
        runs,
        make_extractor(sessions, llm, user_id, prompt_version),
        workers=workers,
        on_done=progress,
    )
    with sessions() as db:
        totals = call_totals(db, user_id, since)
    commit, dirty = git_state()
    run = EvalRun(
        prompt_version=prompt_version,
        model=model,
        runs=runs,
        cases=cases,
        attempts=attempts,
        started_at=started_at,
        seconds=time.perf_counter() - start,
        commit=commit,
        dirty=dirty,
        totals=totals,
        replayed_from=replayed_from,
    )
    out.mkdir(parents=True, exist_ok=True)
    name = f"holdout_{prompt_version}" if run.held_out else prompt_version
    md_path, json_path = report_paths(out, started_at, name, model)
    md_path.write_text(render_markdown(run), encoding="utf-8")
    json_path.write_text(
        json.dumps(to_json(run), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Report: {md_path}\nAnswers: {json_path}")
    return run


def _extract_prompt(version: str) -> str:
    if not version.startswith("extract_"):
        raise argparse.ArgumentTypeError("must be an extraction prompt, e.g. extract_v1")
    try:
        load_prompt(version)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from exc
    return version


def _positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def _ids(value: str) -> list[str]:
    ids = [part.strip() for part in value.split(",") if part.strip()]
    if not ids or not all(re.fullmatch(r"[0-9]{3}", i) for i in ids):
        raise argparse.ArgumentTypeError("case ids like 003,008")
    return ids


if __name__ == "__main__":
    main()
