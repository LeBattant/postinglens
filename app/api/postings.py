import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, UploadFile, status
from pydantic import BaseModel, ConfigDict, Field

from app.api.deps import CurrentUser, DbSession
from app.api.pagination import Page, Pagination
from app.core.config import Settings, get_settings
from app.core.errors import problem_responses
from app.db.models import Posting, PostingSource
from app.services import postings as service
from app.services.storage import Storage, get_storage
from app.services.uploads import MAX_TEXT_CHARS, validate_upload

router = APIRouter(
    prefix="/postings", tags=["postings"], responses=problem_responses(401, 429, 422)
)

PREVIEW_CHARS = 200


class PostingCreate(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT_CHARS, description="The posting text.")


class PostingSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source: PostingSource
    original_filename: str | None
    created_at: datetime
    preview: str = Field(description=f"First {PREVIEW_CHARS} characters of the text.")

    @classmethod
    def from_posting(cls, posting: Posting) -> "PostingSummary":
        return cls(
            id=posting.id,
            source=posting.source,
            original_filename=posting.original_filename,
            created_at=posting.created_at,
            preview=posting.raw_text[:PREVIEW_CHARS],
        )


class PostingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source: PostingSource
    original_filename: str | None
    content_type: str | None
    created_at: datetime
    raw_text: str


@router.post("", status_code=status.HTTP_201_CREATED)
def create_posting(body: PostingCreate, db: DbSession, user: CurrentUser) -> PostingRead:
    """Create a posting from pasted text."""
    return PostingRead.model_validate(service.create_text_posting(db, user, body.text))


@router.post(
    "/upload",
    status_code=status.HTTP_201_CREATED,
    responses=problem_responses(400, 413, 415),
)
def upload_posting(
    file: Annotated[UploadFile, File(description="A PDF or UTF-8 text file.")],
    db: DbSession,
    user: CurrentUser,
    storage: Annotated[Storage, Depends(get_storage)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> PostingRead:
    """Create a posting from an uploaded PDF or text file. The original file is kept."""
    # Read one byte past the limit: enough to know the file is too large without reading it all.
    data = file.file.read(settings.max_upload_bytes + 1)
    upload = validate_upload(
        data,
        declared_type=file.content_type,
        filename=file.filename,
        max_bytes=settings.max_upload_bytes,
    )
    return PostingRead.model_validate(
        service.create_upload_posting(db, storage, user, upload, data)
    )


@router.get("")
def list_postings(db: DbSession, user: CurrentUser, page: Pagination) -> Page[PostingSummary]:
    """Your postings, newest first."""
    postings, total = service.list_postings(db, user, limit=page.limit, offset=page.offset)
    return Page(
        items=[PostingSummary.from_posting(p) for p in postings],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/{posting_id}", responses=problem_responses(404))
def get_posting(posting_id: uuid.UUID, db: DbSession, user: CurrentUser) -> PostingRead:
    return PostingRead.model_validate(service.get_posting(db, user, posting_id))
