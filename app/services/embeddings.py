"""Chunk and embed postings so search_similar_postings can find them (ADR-011)."""

import logging

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.models import Chunk, LLMCallPurpose, Posting, User
from app.llm.client import LLMClient
from app.llm.types import CallMeta
from app.services.chunking import chunk_text

logger = logging.getLogger(__name__)


def ensure_chunks(db: Session, llm: LLMClient, user: User, posting: Posting) -> int:
    """Make sure the posting has embedded chunks. Returns how many were created (0 if up to date).

    Re-embeds when the stored chunks came from a different embedding model: vectors from two
    models live in different spaces, and comparing them gives meaningless similarities.
    """
    stored_models = set(
        db.scalars(select(Chunk.embedding_model).where(Chunk.posting_id == posting.id))
    )
    if stored_models == {llm.embedding_model}:
        return 0

    texts = chunk_text(posting.raw_text)
    if not texts:
        return 0
    # One request for all chunks: a posting has at most ~25 (50,000 chars / 2,000).
    embedding = llm.embed(texts, meta=CallMeta(purpose=LLMCallPurpose.EMBED, user_id=user.id))

    if stored_models:
        logger.info(
            "re-embedding posting",
            extra={
                "posting_id": posting.id,
                "old": sorted(stored_models),
                "new": llm.embedding_model,
            },
        )
        db.execute(delete(Chunk).where(Chunk.posting_id == posting.id))
    db.add_all(
        Chunk(
            posting_id=posting.id,
            chunk_index=index,
            content=content,
            embedding=vector,
            # The configured name, not the response's: a provider returning a dated variant
            # must not make every later call look like a model change.
            embedding_model=llm.embedding_model,
        )
        for index, (content, vector) in enumerate(zip(texts, embedding.vectors, strict=True))
    )
    db.commit()
    return len(texts)
