"""Vector search over posting chunks, always limited to one user's postings."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import Chunk, Posting, User

SNIPPET_CHARS = 300
# Chunks fetched per posting wanted: several chunks of one posting can be the nearest ones, and
# only the best chunk of each posting is kept.
CANDIDATES_PER_RESULT = 4


@dataclass(frozen=True, slots=True)
class SimilarPosting:
    posting_id: uuid.UUID
    snippet: str  # the best-matching chunk, shortened
    similarity: float  # cosine similarity, 1.0 = same direction


def search_similar_postings(
    db: Session,
    user: User,
    query_vector: Sequence[float],
    *,
    limit: int,
    exclude_posting_id: uuid.UUID | None = None,
) -> list[SimilarPosting]:
    # HNSW is approximate and filters *after* the index scan: with only ef_search (40) candidates,
    # a user whose postings are not among the 40 nearest of *all* users would get nothing back.
    # Iterative scans keep reading the index until enough rows pass the filter (pgvector 0.8,
    # ADR-004). SET LOCAL: only for this transaction.
    db.execute(text("SET LOCAL hnsw.iterative_scan = relaxed_order"))

    distance = Chunk.embedding.cosine_distance(query_vector).label("distance")
    query = (
        select(Chunk.posting_id, Chunk.content, distance)
        .join(Posting, Posting.id == Chunk.posting_id)
        .where(Posting.user_id == user.id)
        .order_by(distance)
        .limit(limit * CANDIDATES_PER_RESULT)
    )
    if exclude_posting_id is not None:
        query = query.where(Posting.id != exclude_posting_id)

    best: dict[uuid.UUID, tuple[float, str]] = {}
    for posting_id, content, dist in db.execute(query):
        if posting_id not in best or dist < best[posting_id][0]:
            best[posting_id] = (dist, content)

    # relaxed_order may return rows slightly out of order, so sort again here.
    ranked = sorted(best.items(), key=lambda item: item[1][0])[:limit]
    return [
        SimilarPosting(
            posting_id=posting_id,
            snippet=content[:SNIPPET_CHARS],
            similarity=round(1.0 - dist, 4),
        )
        for posting_id, (dist, content) in ranked
    ]
