"""Posting requirements extraction: tool loop, validation, one repair attempt, normalization."""

import logging
import time
from dataclasses import dataclass

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Extraction, ExtractionStatus, LLMCallPurpose, Posting, User
from app.llm.client import LLMClient
from app.llm.errors import LLMError
from app.llm.prompts import load_prompt, wrap_posting
from app.llm.schema import strict_json_schema
from app.llm.tool_loop import LoopResult, run_tool_loop
from app.llm.toolbox import extraction_tools
from app.llm.tools import ToolContext
from app.llm.types import CallMeta, Message, OutputSchema, Usage
from app.services.embeddings import ensure_chunks
from app.services.requirements import PostingRequirements
from app.services.skills import normalize_skills

logger = logging.getLogger(__name__)

DEFAULT_PROMPT = "extract_v1"
MAX_TOOL_ROUNDS = 3
OUTPUT = OutputSchema(name="posting_requirements", schema=strict_json_schema(PostingRequirements))

REPAIR_MESSAGE = (
    "Your answer is not valid: {errors}\nReply again with the complete, corrected JSON object only."
)


class ExtractionInvalidError(LLMError):
    """The model's answer was still invalid after one repair attempt."""

    def __init__(self, errors: str) -> None:
        super().__init__("The model did not return a valid extraction. Please try again.")
        self.errors = errors


@dataclass(frozen=True, slots=True)
class ExtractionResult:
    requirements: PostingRequirements
    prompt_version: str
    model: str
    model_calls: int
    tool_calls: int
    repaired: bool
    usage: Usage


def extract_requirements(
    context: ToolContext, posting_text: str, *, prompt_version: str = DEFAULT_PROMPT
) -> ExtractionResult:
    """Extract without saving anything. Used by the API (through run_extraction) and the eval."""
    prompt = load_prompt(prompt_version)
    meta = CallMeta(LLMCallPurpose.EXTRACT, prompt.version, context.user.id)
    tools = extraction_tools()

    def loop(messages: list[Message], max_tool_rounds: int) -> LoopResult:
        return run_tool_loop(
            context.llm,
            tools,
            messages,
            context,
            meta=meta,
            output=OUTPUT,
            max_tool_rounds=max_tool_rounds,
        )

    first = loop(
        [Message.system(prompt.text), Message.user(wrap_posting(posting_text))], MAX_TOOL_ROUNDS
    )
    try:
        requirements, final, repaired = _parse(first.content), first, False
    except ValueError as exc:
        # One repair attempt, with the exact errors, in the same conversation. Only one: a model
        # that fails twice will rarely get it right the third time, and every try costs time.
        errors = _summarize(exc)
        logger.warning("extraction invalid, asking for a repair", extra={"errors": errors})
        repair = [*first.messages, Message.user(REPAIR_MESSAGE.format(errors=errors))]
        final = loop(repair, max_tool_rounds=1)
        try:
            requirements, repaired = _parse(final.content), True
        except ValueError as repair_exc:
            raise ExtractionInvalidError(_summarize(repair_exc)) from repair_exc

    return ExtractionResult(
        requirements=normalize_requirements(context.db, requirements),
        prompt_version=prompt.version,
        model=final.model,
        model_calls=first.model_calls + (final.model_calls if repaired else 0),
        tool_calls=first.tool_calls + (final.tool_calls if repaired else 0),
        repaired=repaired,
        usage=_add(first.usage, final.usage) if repaired else first.usage,
    )


def run_extraction(
    db: Session,
    llm: LLMClient,
    user: User,
    posting: Posting,
    *,
    prompt_version: str = DEFAULT_PROMPT,
) -> Extraction:
    """Extract and store the attempt, failed attempts included (they are useful for debugging and
    show up in the eval as failures, instead of disappearing)."""
    context = ToolContext(db=db, user=user, llm=llm, posting_id=posting.id)
    start = time.perf_counter()
    try:
        result = extract_requirements(context, posting.raw_text, prompt_version=prompt_version)
    except LLMError as exc:
        db.rollback()  # whatever the tools left open
        # Stored text is ours, never the provider's message (that is in the logs and llm_calls).
        reason = (
            f"invalid_output: {exc.errors}"
            if isinstance(exc, ExtractionInvalidError)
            else (f"llm_error: {exc.detail}")
        )
        db.add(
            Extraction(
                posting_id=posting.id,
                status=ExtractionStatus.FAILED,
                error=reason[:2000],
                prompt_version=prompt_version,
                model=get_settings().openai_chat_model,
            )
        )
        db.commit()
        logger.warning("extraction failed", extra={"posting_id": posting.id, "reason": reason})
        raise

    extraction = Extraction(
        posting_id=posting.id,
        status=ExtractionStatus.SUCCEEDED,
        data=result.requirements.model_dump(mode="json"),
        prompt_version=result.prompt_version,
        model=result.model,
    )
    db.add(extraction)
    db.commit()
    logger.info(
        "extraction finished",
        extra={
            "posting_id": posting.id,
            "extraction_id": extraction.id,
            "prompt_version": result.prompt_version,
            "model_calls": result.model_calls,
            "tool_calls": result.tool_calls,
            "repaired": result.repaired,
            "input_tokens": result.usage.input_tokens,
            "output_tokens": result.usage.output_tokens,
            "duration_ms": round((time.perf_counter() - start) * 1000),
        },
    )
    # Embed the posting so later extractions can find it with search_similar_postings. Best
    # effort: the extraction is stored and correct either way, and the next extraction of this
    # posting retries (ensure_chunks only embeds what is missing).
    try:
        ensure_chunks(db, llm, user, posting)
    except LLMError:
        db.rollback()
        logger.warning(
            "embedding failed; posting not searchable yet", extra={"posting_id": posting.id}
        )
    return extraction


def normalize_requirements(db: Session, requirements: PostingRequirements) -> PostingRequirements:
    """Canonical skill names, no duplicates, and a skill in at most one list.

    Done in code even though the model was asked to use lookup_skill_aliases: the result must not
    depend on whether the model followed that instruction.
    """
    canonical = normalize_skills(
        db, [*requirements.required_skills, *requirements.nice_to_have_skills]
    )
    required = _clean(requirements.required_skills, canonical, exclude=set())
    nice = _clean(
        requirements.nice_to_have_skills, canonical, exclude={s.lower() for s in required}
    )
    return requirements.model_copy(
        update={"required_skills": required, "nice_to_have_skills": nice}
    )


def _clean(skills: list[str], canonical: dict[str, str | None], exclude: set[str]) -> list[str]:
    seen = set(exclude)
    cleaned = []
    for raw in skills:
        name = canonical.get(raw) or " ".join(raw.split())
        if name and name.lower() not in seen:
            seen.add(name.lower())
            cleaned.append(name)
    return cleaned


def _parse(content: str | None) -> PostingRequirements:
    if not content or not content.strip():
        raise ValueError("the answer was empty")
    return PostingRequirements.model_validate_json(content)  # ValidationError is a ValueError


def _summarize(exc: ValueError) -> str:
    if isinstance(exc, ValidationError):
        parts = [
            f"{'.'.join(str(p) for p in e['loc']) or 'answer'}: {e['msg']}"
            for e in exc.errors(include_url=False, include_input=False)[:10]
        ]
        return "; ".join(parts)
    return str(exc)


def _add(a: Usage, b: Usage) -> Usage:
    return Usage(
        input_tokens=a.input_tokens + b.input_tokens,
        output_tokens=a.output_tokens + b.output_tokens,
        cached_input_tokens=a.cached_input_tokens + b.cached_input_tokens,
    )
