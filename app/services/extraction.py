"""Posting requirements extraction: tool loop, validation, one repair attempt, normalization."""

import logging
import time
from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import Extraction, ExtractionStatus, LLMCallPurpose, Posting, User
from app.llm.client import LLMClient
from app.llm.errors import LLMError
from app.llm.prompts import load_prompt, wrap_posting
from app.llm.structured import InvalidOutputError, output_schema, run_structured
from app.llm.toolbox import extraction_tools
from app.llm.tools import ToolContext
from app.llm.types import CallMeta, Message, Usage
from app.services.embeddings import ensure_chunks
from app.services.requirements import PostingRequirements
from app.services.skills import clean_skill_list, normalize_skills

logger = logging.getLogger(__name__)

# extract_v4 won on the gold set and on the held-out set (ADR-031, eval/reports/*_compare_*).
DEFAULT_PROMPT = "extract_v4"
MAX_TOOL_ROUNDS = 3
OUTPUT = output_schema("posting_requirements", PostingRequirements)
INVALID_DETAIL = "The model did not return a valid extraction. Please try again."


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
    result = run_structured(
        context,
        PostingRequirements,
        [Message.system(prompt.text), Message.user(wrap_posting(posting_text))],
        meta=CallMeta(LLMCallPurpose.EXTRACT, prompt.version, context.user.id),
        output=OUTPUT,
        tools=extraction_tools(),
        max_tool_rounds=MAX_TOOL_ROUNDS,
        invalid_detail=INVALID_DETAIL,
    )
    return ExtractionResult(
        requirements=normalize_requirements(context.db, result.value),
        prompt_version=prompt.version,
        model=result.model,
        model_calls=result.model_calls,
        tool_calls=result.tool_calls,
        repaired=result.repaired,
        usage=result.usage,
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
            if isinstance(exc, InvalidOutputError)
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
    required = clean_skill_list(requirements.required_skills, canonical)
    nice = clean_skill_list(requirements.nice_to_have_skills, canonical, exclude=required)
    return requirements.model_copy(
        update={"required_skills": required, "nice_to_have_skills": nice}
    )
