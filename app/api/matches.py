import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, DbSession, LlmRateLimit
from app.api.pagination import Page, Pagination
from app.core.errors import problem_responses
from app.db.models import Match
from app.llm.client import LLMClient, get_optional_llm_client
from app.services import matches as service
from app.services.matching import MatchScores
from app.services.postings import get_posting
from app.services.profiles import get_profile

router = APIRouter(
    prefix="/postings/{posting_id}/matches",
    tags=["matches"],
    responses=problem_responses(401, 429, 404, 422),
)


class MatchRead(BaseModel):
    id: uuid.UUID
    posting_id: uuid.UUID
    profile_id: uuid.UUID
    extraction_id: uuid.UUID = Field(description="The extraction whose requirements were scored.")
    overall: int = Field(description="0 to 100.")
    scores: MatchScores
    explanation: str | None = Field(description="Null when the LLM was unavailable or failed.")
    explanation_error: str | None
    prompt_version: str | None
    model: str | None
    created_at: datetime

    @classmethod
    def of(cls, row: Match) -> "MatchRead":
        return cls(
            id=row.id,
            posting_id=row.posting_id,
            profile_id=row.profile_id,
            extraction_id=row.extraction_id,
            overall=row.overall,
            scores=service.match_scores(row),
            explanation=row.explanation,
            explanation_error=row.explanation_error,
            prompt_version=row.prompt_version,
            model=row.model,
            created_at=row.created_at,
        )


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses=problem_responses(409),
    dependencies=[LlmRateLimit],
)
def create_match(
    posting_id: uuid.UUID,
    profile_id: Annotated[uuid.UUID, Query(description="The profile to match against.")],
    db: DbSession,
    user: CurrentUser,
    llm: Annotated[LLMClient | None, Depends(get_optional_llm_client)],
) -> MatchRead:
    """Score the posting's latest successful extraction against a profile and explain the result.

    The scores are computed in code. The explanation comes from the LLM and takes a few seconds;
    without a configured LLM (or if it fails) the match is returned without one.
    """
    posting = get_posting(db, user, posting_id)  # 404 for other users' postings
    profile = get_profile(db, user, profile_id)  # ...and for other users' profiles
    match = service.create_match(db, llm, user, posting, profile, today=datetime.now(UTC).date())
    return MatchRead.of(match)


@router.get("")
def list_matches(
    posting_id: uuid.UUID, db: DbSession, user: CurrentUser, page: Pagination
) -> Page[MatchRead]:
    """The posting's matches, newest first."""
    posting = get_posting(db, user, posting_id)
    rows, total = service.list_matches(db, posting, limit=page.limit, offset=page.offset)
    return Page(
        items=[MatchRead.of(r) for r in rows], total=total, limit=page.limit, offset=page.offset
    )
