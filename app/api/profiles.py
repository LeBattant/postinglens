import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser, DbSession, LlmRateLimit
from app.api.pagination import Page, Pagination
from app.core.errors import problem_responses
from app.db.models import Profile
from app.llm.client import LLMClient, get_llm_client
from app.services import profiles as service
from app.services.candidate_profile import CandidateProfile

router = APIRouter(
    prefix="/profiles", tags=["profiles"], responses=problem_responses(401, 429, 422)
)

MAX_CV_CHARS = 20_000  # a long CV is ~5 pages; more is almost certainly not a CV


class ProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200, description='e.g. "Backend CV".')
    profile: CandidateProfile


class ProfileFromText(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    text: str = Field(
        min_length=1, max_length=MAX_CV_CHARS, description="A CV or self-description."
    )


class ProfileSummary(BaseModel):
    id: uuid.UUID
    name: str
    skills: int = Field(description="Number of skills in the profile.")
    created_at: datetime
    updated_at: datetime


class ProfileRead(BaseModel):
    id: uuid.UUID
    name: str
    profile: CandidateProfile
    raw_text: str | None = Field(description="The text it was structured from, if any.")
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, row: Profile) -> "ProfileRead":
        return cls(
            id=row.id,
            name=row.name,
            profile=CandidateProfile.model_validate(row.data),
            raw_text=row.raw_text,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_profile(body: ProfileCreate, db: DbSession, user: CurrentUser) -> ProfileRead:
    """Create a profile from structured JSON. Skill names are normalized."""
    return ProfileRead.of(service.create_profile(db, user, name=body.name, profile=body.profile))


@router.post(
    "/from-text",
    status_code=status.HTTP_201_CREATED,
    responses=problem_responses(502),
    dependencies=[LlmRateLimit],
)
def create_profile_from_text(
    body: ProfileFromText,
    db: DbSession,
    user: CurrentUser,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> ProfileRead:
    """Create a profile from a pasted CV; the LLM structures it (takes several seconds)."""
    return ProfileRead.of(
        service.create_profile_from_text(db, llm, user, name=body.name, text=body.text)
    )


@router.get("")
def list_profiles(db: DbSession, user: CurrentUser, page: Pagination) -> Page[ProfileSummary]:
    """Your profiles, newest first."""
    rows, total = service.list_profiles(db, user, limit=page.limit, offset=page.offset)
    return Page(
        items=[
            ProfileSummary(
                id=r.id,
                name=r.name,
                skills=len(r.data.get("skills", [])),
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in rows
        ],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{profile_id}", responses=problem_responses(404))
def get_profile(profile_id: uuid.UUID, db: DbSession, user: CurrentUser) -> ProfileRead:
    return ProfileRead.of(service.get_profile(db, user, profile_id))
