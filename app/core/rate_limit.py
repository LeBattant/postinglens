"""Token-bucket rate limiting per API key, stored in Postgres (ADR-015).

Each key has a bucket of `capacity` tokens that refills continuously. A request takes `cost`
tokens or is refused with 429. Refill and take happen in one statement under a row lock, so two
concurrent requests on the same key cannot both spend the same token, and the bucket is shared by
every container that serves the API (an in-memory bucket would not be on Lambda).
"""

import math
import uuid
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

_TAKE = text(
    """
    WITH now AS (SELECT clock_timestamp() AS ts),
    bucket AS (
        SELECT k.id,
               n.ts,
               LEAST(
                   CAST(:capacity AS double precision),
                   COALESCE(k.rate_tokens, CAST(:capacity AS double precision))
                   + GREATEST(
                       EXTRACT(EPOCH FROM (n.ts - COALESCE(k.rate_updated_at, n.ts))), 0
                   ) * CAST(:per_second AS double precision)
               ) AS available
        FROM api_keys AS k, now AS n
        WHERE k.id = :key_id
        FOR UPDATE OF k
    )
    UPDATE api_keys AS k
    SET rate_tokens = CASE WHEN b.available >= :cost THEN b.available - :cost ELSE b.available END,
        rate_updated_at = b.ts
    FROM bucket AS b
    WHERE k.id = b.id
    RETURNING b.available
    """
)


@dataclass(frozen=True, slots=True)
class Decision:
    allowed: bool
    remaining: float  # tokens left after this request (or available, when refused)
    retry_after_seconds: int  # 0 when allowed


def take(
    db: Session,
    key_id: uuid.UUID,
    *,
    cost: int,
    capacity: int,
    refill_per_minute: float,
) -> Decision:
    """Take `cost` tokens from the key's bucket, refilling it first. Commits at once: the row lock
    must not be held for the rest of the request (an extraction waits seconds for the LLM)."""
    if cost > capacity:
        raise ValueError(f"cost {cost} can never fit in a bucket of {capacity}")
    per_second = refill_per_minute / 60
    available = db.execute(
        _TAKE,
        {"key_id": key_id, "cost": cost, "capacity": capacity, "per_second": per_second},
    ).scalar_one()
    db.commit()
    if available >= cost:
        return Decision(allowed=True, remaining=available - cost, retry_after_seconds=0)
    needed = cost - available
    return Decision(
        allowed=False,
        remaining=available,
        retry_after_seconds=max(1, math.ceil(needed / per_second)),
    )
