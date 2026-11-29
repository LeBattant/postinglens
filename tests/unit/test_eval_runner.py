"""Running the extractor over the gold cases (eval/runner.py), with a fake extractor."""

import threading
from collections.abc import Callable

import pytest

from app.llm.errors import LLMError
from app.llm.structured import InvalidOutputError
from app.llm.types import Usage
from app.services.extraction import ExtractionResult
from eval.gold import GoldCase, load_gold
from eval.runner import run_attempts

CASES = load_gold()[:3]


def result_for(case: GoldCase) -> ExtractionResult:
    return ExtractionResult(
        requirements=case.expected,
        prompt_version="extract_v2",
        model="fake-model-2026",
        model_calls=2,
        tool_calls=1,
        repaired=False,
        usage=Usage(),
    )


class Recorder:
    """Records the order of calls; thread-safe for the parallel test."""

    def __init__(self, behaviour: Callable[[GoldCase, int], ExtractionResult] | None = None):
        self.calls: list[str] = []
        self._lock = threading.Lock()
        self._behaviour = behaviour

    def __call__(self, case: GoldCase) -> ExtractionResult:
        with self._lock:
            self.calls.append(case.id)
            n = len(self.calls)
        return self._behaviour(case, n) if self._behaviour else result_for(case)


def test_every_case_runs_the_given_number_of_times() -> None:
    extract = Recorder()
    seen: list[tuple[str, int]] = []

    attempts = run_attempts(
        CASES, 2, extract, workers=1, on_done=lambda a: seen.append((a.case_id, a.run))
    )

    # Queued run by run: an interrupted eval has whole runs, not every try of the first case.
    assert extract.calls == ["001", "002", "003", "001", "002", "003"]
    assert [(a.case_id, a.run) for a in attempts] == [
        ("001", 1), ("001", 2), ("002", 1), ("002", 2), ("003", 1), ("003", 2),
    ]  # fmt: skip
    assert sorted(seen) == [(a.case_id, a.run) for a in attempts]
    first = attempts[0]
    assert first.got == CASES[0].expected
    assert (first.model, first.model_calls, first.tool_calls, first.error) == (
        "fake-model-2026",
        2,
        1,
        None,
    )


def test_parallel_workers_run_everything_once() -> None:
    extract = Recorder()

    attempts = run_attempts(CASES, 3, extract, workers=4)

    assert sorted(extract.calls) == sorted([c.id for c in CASES] * 3)
    assert len({(a.case_id, a.run) for a in attempts}) == 9


@pytest.mark.parametrize(
    ("error", "reason"),
    [
        (LLMError("The language model failed."), "LLM error: The language model failed."),
        (
            InvalidOutputError("not valid", "deadline: invalid date"),
            "invalid output: deadline: invalid date",
        ),
    ],
)
def test_a_model_failure_is_recorded_not_raised(error: LLMError, reason: str) -> None:
    def fail_second(case: GoldCase, n: int) -> ExtractionResult:
        if n == 2:
            raise error
        return result_for(case)

    attempts = run_attempts(CASES, 1, Recorder(fail_second), workers=1)

    failed = [a for a in attempts if a.got is None]
    assert [(a.case_id, a.error) for a in failed] == [("002", reason)]


def test_a_bug_is_not_hidden_as_a_model_failure() -> None:
    def crash(case: GoldCase, n: int) -> ExtractionResult:
        raise KeyError("bug")

    with pytest.raises(KeyError):
        run_attempts(CASES, 1, Recorder(crash), workers=1)


def test_ctrl_c_stops_queued_extractions_from_starting() -> None:
    # Every queued job is a paid API call: after Ctrl-C only the ones already running may finish.
    # Ctrl-C arrives in the main thread, which is where on_done runs.
    release = threading.Event()

    def slow_after_first(case: GoldCase, n: int) -> ExtractionResult:
        if n > 1:
            release.wait(timeout=5)  # still running while the main thread handles Ctrl-C
        return result_for(case)

    def ctrl_c(_: object) -> None:
        threading.Timer(0.2, release.set).start()
        raise KeyboardInterrupt

    extract = Recorder(slow_after_first)

    with pytest.raises(KeyboardInterrupt):
        run_attempts(CASES, 3, extract, workers=1, on_done=ctrl_c)

    assert len(extract.calls) <= 2  # the finished one, and at most one per worker in flight
