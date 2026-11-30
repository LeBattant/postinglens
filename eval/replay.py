"""Replaying recorded model answers through the real eval (step 2.9): the CI smoke test.

    make eval-smoke           replay eval/fixtures/smoke_extract_v3.json; fails on any difference
    make eval-smoke-record    re-record it from a saved eval run (no API calls)

The recording holds real answers from a paid run (the .json next to an eval report) and the
scores they got. Replaying them runs everything but the model: validation, skill normalization
in Postgres, the runner, scoring and the report. If the scores differ from the recorded ones, a
code change changed what the eval measures. Re-record only when that change is intended.
"""

import argparse
import json
import re
import threading
from collections import deque
from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from app.llm.errors import LLMError
from app.llm.prompts import wrap_posting
from app.llm.types import (
    CallMeta,
    ChatResponse,
    EmbeddingResponse,
    Message,
    OutputSchema,
    ToolSpec,
    Usage,
)
from app.services.requirements import PostingRequirements
from eval.gold import GoldCase, load_gold
from eval.report import Scores, from_json, restrict_run

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
SMOKE = FIXTURES_DIR / "smoke_extract_v3.json"
SMOKE_CASES = ("001", "008", "013")  # baseline, prompt injection, French
_BLOCK = re.compile(r'<posting id="[0-9a-f]{8}">\n(.*?)\n</posting id="[0-9a-f]{8}">', re.S)


class Recording(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str  # the eval run the answers come from
    prompt_version: str
    model: str
    runs: int = Field(ge=1)
    # Case id -> one answer per run, in run order; null for a failed extraction.
    answers: dict[str, list[PostingRequirements | None]]
    # Field -> the score the answers got when recorded (mean over the runs).
    expected: dict[str, float]


def record(run_path: Path, case_ids: Sequence[str]) -> Recording:
    data = json.loads(run_path.read_text(encoding="utf-8"))
    run = restrict_run(from_json(data, load_gold()), set(case_ids))
    missing = set(case_ids) - {c.id for c in run.cases}
    if missing:
        raise ValueError(f"cases not in {run_path}: {', '.join(sorted(missing))}")
    answers = {
        case_id: [a.got for a in sorted(run.attempts, key=lambda a: a.run) if a.case_id == case_id]
        for case_id in case_ids
    }
    return Recording(
        source=run_path.as_posix(),
        prompt_version=run.prompt_version,
        model=run.model,
        runs=run.runs,
        answers=answers,
        expected=field_means(Scores(run)),
    )


def field_means(scores: Scores) -> dict[str, float]:
    return {f.field: round(f.score.mean, 6) for f in scores.fields()}


def differences(expected: dict[str, float], got: dict[str, float]) -> list[str]:
    return [
        f"{field}: recorded {expected[field]:.4f}, replayed {got.get(field, float('nan')):.4f}"
        for field in expected
        if abs(expected[field] - got.get(field, float("nan"))) > 1e-6 or field not in got
    ]


class ReplayLLMClient:
    """Plays a recording back in place of OpenAI. It finds the case by the posting text in the
    user message and answers with that case's next recorded answer, so it needs one worker:
    with several, two runs of one case could take each other's answers."""

    embedding_model = "replay"

    def __init__(self, recording: Recording, cases: Sequence[GoldCase]) -> None:
        self.model = recording.model
        self._lock = threading.Lock()
        self._queues = {cid: deque(answers) for cid, answers in recording.answers.items()}
        # The text as it appears in the message: tags inside a posting are defanged.
        self._case_by_text = {
            _block(wrap_posting(c.text)): c.id for c in cases if c.id in recording.answers
        }

    def chat(
        self,
        messages: Sequence[Message],
        *,
        meta: CallMeta,
        tools: Sequence[ToolSpec] = (),
        output: OutputSchema | None = None,
    ) -> ChatResponse:
        user = next((m.content for m in messages if m.role == "user"), None) or ""
        case_id = self._case_by_text.get(_block(user))
        if case_id is None:
            raise LLMError("replay: no recorded answers for this posting")
        with self._lock:
            queue = self._queues[case_id]
            if not queue:
                raise LLMError(f"replay: no recorded answer left for case {case_id}")
            answer = queue.popleft()
        if answer is None:
            raise LLMError(f"replay: the recorded extraction of case {case_id} failed")
        return ChatResponse(
            message=Message(role="assistant", content=answer.model_dump_json()),
            usage=Usage(),
            model=self.model,
            finish_reason="stop",
        )

    def embed(self, texts: Sequence[str], *, meta: CallMeta) -> EmbeddingResponse:
        raise LLMError("replay: recordings hold no embeddings")


def _block(message: str) -> str:
    found = _BLOCK.search(message)
    return found.group(1) if found else ""


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m eval.replay", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("record", help="write a recording from a saved eval run")
    rec.add_argument("run", type=Path, help="an eval run's .json")
    rec.add_argument("--cases", default=",".join(SMOKE_CASES))
    rec.add_argument("--out", type=Path, default=SMOKE)
    args = parser.parse_args(argv)
    recording = record(args.run, [c.strip() for c in args.cases.split(",") if c.strip()])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        recording.model_dump_json(indent=2, exclude_none=False) + "\n", encoding="utf-8"
    )
    print(f"Recorded {len(recording.answers)} cases x {recording.runs} runs to {args.out}")


if __name__ == "__main__":
    main()
