"""Running the extractor over the gold cases, several times each, in parallel.

The extractor is passed in, so this module needs neither a database nor a model: run_eval.py
gives it the real one, the tests a fake.
"""

import time
from collections.abc import Callable, Sequence
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from app.llm.errors import LLMError
from app.llm.structured import InvalidOutputError
from app.services.extraction import ExtractionResult
from app.services.requirements import PostingRequirements
from eval.gold import GoldCase

Extract = Callable[[GoldCase], ExtractionResult]


@dataclass(frozen=True, slots=True)
class Attempt:
    """One extraction of one case."""

    case_id: str
    run: int  # 1-based
    got: PostingRequirements | None  # None: the extraction failed
    seconds: float
    error: str | None = None
    model: str | None = None  # as the API reported it, e.g. "gpt-5-mini-2025-08-07"
    repaired: bool = False
    model_calls: int = 0
    tool_calls: int = 0


def run_attempts(
    cases: Sequence[GoldCase],
    runs: int,
    extract: Extract,
    *,
    workers: int,
    on_done: Callable[[Attempt], None] = lambda _: None,
) -> list[Attempt]:
    """Every case `runs` times. Returns the attempts sorted by case, then run.

    Jobs are queued run by run, so an eval stopped halfway has complete runs rather than all
    tries of the first few cases.
    """
    jobs = [(case, run) for run in range(1, runs + 1) for case in cases]
    attempts = run_parallel(
        jobs, lambda job: _attempt(extract, job[0], job[1]), workers=workers, on_done=on_done
    )
    return sorted(attempts, key=lambda a: (a.case_id, a.run))


def run_parallel[T, R](
    items: Sequence[T],
    work: Callable[[T], R],
    *,
    workers: int,
    on_done: Callable[[R], None] = lambda _: None,
) -> list[R]:
    """`work` on every item, `workers` at a time; results in the order they finish.

    On Ctrl-C (or any error) queued items are cancelled before they start: each one would be a
    paid API call. Only the ones already running finish.
    """
    results: list[R] = []
    executor = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="eval")
    try:
        futures: list[Future[R]] = [executor.submit(work, item) for item in items]
        for future in as_completed(futures):
            result = future.result()
            results.append(result)
            on_done(result)
    except BaseException:
        executor.shutdown(wait=True, cancel_futures=True)
        raise
    executor.shutdown()
    return results


def _attempt(extract: Extract, case: GoldCase, run: int) -> Attempt:
    start = time.perf_counter()
    try:
        result = extract(case)
    except LLMError as exc:
        # A failure is a result, not a crash: the report counts it, and scores it as wrong.
        reason = (
            f"invalid output: {exc.errors}"
            if isinstance(exc, InvalidOutputError)
            else f"LLM error: {exc.detail}"
        )
        return Attempt(case.id, run, None, time.perf_counter() - start, error=reason)
    return Attempt(
        case.id,
        run,
        result.requirements,
        time.perf_counter() - start,
        model=result.model,
        repaired=result.repaired,
        model_calls=result.model_calls,
        tool_calls=result.tool_calls,
    )
