"""Matching a posting against a profile: deterministic scores, then an LLM explanation (ADR-014)."""

import json
import logging
import time
from dataclasses import dataclass
from datetime import date
from typing import Any

from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError
from app.db.models import (
    Extraction,
    ExtractionStatus,
    LLMCallPurpose,
    Match,
    Posting,
    Profile,
    User,
)
from app.llm.client import LLMClient
from app.llm.errors import LLMError
from app.llm.prompts import load_prompt, wrap_untrusted
from app.llm.schema import StrictModel
from app.llm.structured import InvalidOutputError, output_schema, run_structured
from app.llm.toolbox import matching_tools
from app.llm.tools import ToolContext
from app.llm.types import CallMeta, Message
from app.services.candidate_profile import CandidateProfile
from app.services.match_facts import match_facts
from app.services.matching import MatchScores, score_match
from app.services.requirements import PostingRequirements

logger = logging.getLogger(__name__)

DEFAULT_PROMPT = "explain_v1"
MAX_TOOL_ROUNDS = 2


class MatchExplanation(StrictModel):
    explanation: str = Field(min_length=1, max_length=1500, description="3 to 5 sentences.")


OUTPUT = output_schema("match_explanation", MatchExplanation)
INVALID_DETAIL = "The model did not return a valid explanation."


def latest_extraction(db: Session, posting: Posting) -> Extraction:
    extraction = db.scalar(
        select(Extraction)
        .where(
            Extraction.posting_id == posting.id,
            Extraction.status == ExtractionStatus.SUCCEEDED,
        )
        .order_by(Extraction.created_at.desc())
        .limit(1)
    )
    if extraction is None:
        raise ConflictError(
            "This posting has no successful extraction yet. "
            f"Run POST /postings/{posting.id}/extractions first."
        )
    return extraction


def create_match(
    db: Session,
    llm: LLMClient | None,
    user: User,
    posting: Posting,
    profile: Profile,
    *,
    today: date,
    prompt_version: str = DEFAULT_PROMPT,
) -> Match:
    """Score, then explain. The scores never depend on the LLM: if the explanation fails (or no
    model is configured), the match is still stored and returned, without an explanation."""
    extraction = latest_extraction(db, posting)
    requirements = PostingRequirements.model_validate(extraction.data)
    scores = score_match(requirements, CandidateProfile.model_validate(profile.data), today=today)

    explanation: str | None = None
    error: str | None = None
    model: str | None = None
    used_prompt: str | None = None
    start = time.perf_counter()
    if llm is None:
        error = "llm_not_configured"
    else:
        used_prompt = prompt_version
        try:
            context = ToolContext(
                db=db, user=user, llm=llm, posting_id=posting.id, profile_id=profile.id
            )
            explained = explain_match(context, requirements, scores, prompt_version=prompt_version)
            explanation, model = explained.explanation, explained.model
        except LLMError as exc:
            db.rollback()  # whatever the tools left open; the scores are already computed
            error = (
                f"invalid_output: {exc.errors}"
                if isinstance(exc, InvalidOutputError)
                else f"llm_error: {exc.detail}"
            )
            logger.warning("match explanation failed", extra={"reason": error})

    match = Match(
        posting_id=posting.id,
        profile_id=profile.id,
        extraction_id=extraction.id,
        overall=scores.overall,
        scores=scores.model_dump(mode="json"),
        explanation=explanation,
        explanation_error=error,
        prompt_version=used_prompt,
        model=model,
    )
    db.add(match)
    db.commit()
    logger.info(
        "match created",
        extra={
            "match_id": match.id,
            "overall": scores.overall,
            "explained": explanation is not None,
            "duration_ms": round((time.perf_counter() - start) * 1000),
        },
    )
    return match


@dataclass(frozen=True, slots=True)
class ExplanationResult:
    explanation: str
    model: str
    prompt_version: str


def match_data(requirements: PostingRequirements, scores: MatchScores) -> str:
    """The requirements and the scores as JSON: what `explain_v1` reads."""
    return json.dumps(_match_fields(requirements, scores), ensure_ascii=False)


def match_data_with_facts(requirements: PostingRequirements, scores: MatchScores) -> str:
    """The same, with the verdict and the ranked gaps (from `explain_v2` on)."""
    facts = match_facts(requirements, scores).model_dump(mode="json")
    return json.dumps({"facts": facts, **_match_fields(requirements, scores)}, ensure_ascii=False)


def _match_fields(requirements: PostingRequirements, scores: MatchScores) -> dict[str, Any]:
    return {
        "posting": requirements.model_dump(mode="json"),
        "match": scores.model_dump(mode="json"),
    }


def explain_match(
    context: ToolContext,
    requirements: PostingRequirements,
    scores: MatchScores,
    *,
    prompt_version: str = DEFAULT_PROMPT,
) -> ExplanationResult:
    """Explain without storing anything. Used by create_match and by the judge eval. The context
    needs profile_id for get_profile_section."""
    prompt = load_prompt(prompt_version)
    # explain_v1 keeps the input it was measured with.
    data = match_data if prompt_version == "explain_v1" else match_data_with_facts
    # Our own data, but built from untrusted text (skill names, titles come from the posting and
    # the CV), so it is wrapped like any untrusted input.
    result = run_structured(
        context,
        MatchExplanation,
        [
            Message.system(prompt.text),
            Message.user(
                wrap_untrusted("match", data(requirements, scores), "Explain this match.")
            ),
        ],
        meta=CallMeta(LLMCallPurpose.EXPLAIN, prompt.version, context.user.id),
        output=OUTPUT,
        tools=matching_tools(),
        max_tool_rounds=MAX_TOOL_ROUNDS,
        invalid_detail=INVALID_DETAIL,
    )
    return ExplanationResult(result.value.explanation, result.model, prompt.version)


def list_matches(
    db: Session, posting: Posting, *, limit: int, offset: int
) -> tuple[list[Match], int]:
    of_posting = Match.posting_id == posting.id
    total = db.scalar(select(func.count()).select_from(Match).where(of_posting)) or 0
    rows = db.scalars(
        select(Match)
        .where(of_posting)
        .order_by(Match.created_at.desc(), Match.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), total


def match_scores(match: Match) -> MatchScores:
    return MatchScores.model_validate(match.scores)
