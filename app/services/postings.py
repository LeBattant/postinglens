"""Posting use cases. Every query is scoped to the user who owns the data."""

import logging
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.models import Posting, PostingSource, User
from app.services.storage import Storage, posting_upload_key
from app.services.uploads import EXTENSIONS, ValidatedUpload, normalize_text

logger = logging.getLogger(__name__)


def create_text_posting(db: Session, user: User, text: str) -> Posting:
    posting = Posting(user_id=user.id, source=PostingSource.TEXT, raw_text=normalize_text(text))
    db.add(posting)
    db.commit()
    logger.info("posting created", extra={"posting_id": posting.id, "source": "text"})
    return posting


def create_upload_posting(
    db: Session, storage: Storage, user: User, upload: ValidatedUpload, data: bytes
) -> Posting:
    key = posting_upload_key(user.id, EXTENSIONS[upload.content_type])
    storage.put(key, data, upload.content_type)
    posting = Posting(
        user_id=user.id,
        source=PostingSource.UPLOAD,
        raw_text=upload.text,
        original_filename=upload.filename,
        content_type=upload.content_type,
        storage_key=key,
    )
    db.add(posting)
    try:
        db.commit()
    except Exception:
        # Without the row nothing points at the file any more: remove it instead of leaking it.
        db.rollback()
        storage.delete(key)
        raise
    logger.info("posting created", extra={"posting_id": posting.id, "source": "upload"})
    return posting


def get_posting(db: Session, user: User, posting_id: uuid.UUID) -> Posting:
    # Filtering on user_id in the query (not checking afterwards) means another user's posting
    # is indistinguishable from a missing one: both are 404.
    posting = db.scalar(select(Posting).where(Posting.id == posting_id, Posting.user_id == user.id))
    if posting is None:
        raise NotFoundError("Posting not found.")
    return posting


def list_postings(db: Session, user: User, *, limit: int, offset: int) -> tuple[list[Posting], int]:
    owned = Posting.user_id == user.id
    total = db.scalar(select(func.count()).select_from(Posting).where(owned)) or 0
    postings = db.scalars(
        select(Posting)
        .where(owned)
        # id as tie-breaker: rows created in the same transaction share created_at, and pages
        # must not overlap or skip rows.
        .order_by(Posting.created_at.desc(), Posting.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(postings), total
