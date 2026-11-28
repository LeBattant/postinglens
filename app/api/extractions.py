import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, LlmRateLimit
from app.api.pagination import Page, Pagination
from app.core.errors import problem_responses
from app.db.models import Extraction, ExtractionStatus
from app.llm.client import LLMClient, get_llm_client
from app.services import extraction as service
from app.services.postings import get_posting
from app.services.requirements import PostingRequirements

router = APIRouter(
    prefix="/postings/{posting_id}/extractions",
    tags=["extractions"],
    responses=problem_responses(401, 429, 404, 422),
)


class ExtractionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    posting_id: uuid.UUID
    status: ExtractionStatus
    data: PostingRequirements | None  # null when status is "failed"
    error: str | None
    prompt_version: str
    model: str
    created_at: datetime


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses=problem_responses(502),
    dependencies=[LlmRateLimit],
)
def create_extraction(
    posting_id: uuid.UUID,
    db: DbSession,
    user: CurrentUser,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> ExtractionRead:
    """Extract the posting's requirements with the LLM (takes several seconds).

    Each call is a new attempt, so it can be re-run. A failed attempt is still stored and
    listed, and the request returns 502.
    """
    posting = get_posting(db, user, posting_id)  # 404 for other users' postings
    return ExtractionRead.model_validate(service.run_extraction(db, llm, user, posting))


@router.get("")
def list_extractions(
    posting_id: uuid.UUID, db: DbSession, user: CurrentUser, page: Pagination
) -> Page[ExtractionRead]:
    """The posting's extraction attempts, newest first."""
    get_posting(db, user, posting_id)
    of_posting = Extraction.posting_id == posting_id
    total = db.scalar(select(func.count()).select_from(Extraction).where(of_posting)) or 0
    rows = db.scalars(
        select(Extraction)
        .where(of_posting)
        .order_by(Extraction.created_at.desc(), Extraction.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    ).all()
    return Page(
        items=[ExtractionRead.model_validate(r) for r in rows],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )
