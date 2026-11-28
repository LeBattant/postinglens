"""Shared FastAPI dependencies. Routes use the aliases: `db: DbSession`, `user: CurrentUser`.

Every route that takes a `CurrentUser` is rate limited (1 token per request); routes that call
the LLM add `dependencies=[LlmRateLimit]` for the rest of their cost. The access-matrix test
checks both for every route.
"""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import rate_limit
from app.core.config import Settings, get_settings
from app.core.errors import AuthenticationError, RateLimitedError
from app.core.security import hash_api_key
from app.db.models import ApiKey, User
from app.db.session import get_db

DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]

# auto_error=False: a missing key goes through our handler (problem+json 401), not FastAPI's 403.
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False, description="Your API key.")

# Writing last_used_at on every request would turn every read into a write.
LAST_USED_RESOLUTION = timedelta(minutes=5)


def get_current_key(
    db: DbSession, api_key: Annotated[str | None, Security(api_key_header)]
) -> ApiKey:
    if not api_key:
        raise AuthenticationError("Missing API key. Send it in the X-API-Key header.")

    # Lookup by hash (unique index). Comparing in the database is not a timing leak: an attacker
    # cannot steer the SHA-256 of their guess towards a stored hash.
    key = db.scalar(
        select(ApiKey).where(ApiKey.key_hash == hash_api_key(api_key), ApiKey.revoked_at.is_(None))
    )
    if key is None:
        # Same message for unknown and revoked keys: do not tell an attacker which one it was.
        raise AuthenticationError("Invalid API key.")

    now = datetime.now(UTC)
    if key.last_used_at is None or now - key.last_used_at > LAST_USED_RESOLUTION:
        key.last_used_at = now
        db.commit()
    return key


CurrentKey = Annotated[ApiKey, Depends(get_current_key)]


def _charge(db: Session, key: ApiKey, settings: Settings, cost: int) -> None:
    if not settings.rate_limit_enabled or cost <= 0:
        return
    decision = rate_limit.take(
        db,
        key.id,
        cost=cost,
        capacity=settings.rate_limit_capacity,
        refill_per_minute=settings.rate_limit_refill_per_minute,
    )
    if not decision.allowed:
        seconds = decision.retry_after_seconds
        raise RateLimitedError(
            seconds, f"Rate limit exceeded for this API key. Try again in {seconds} s."
        )


def get_current_user(db: DbSession, key: CurrentKey, settings: AppSettings) -> User:
    """The key's owner. Also the rate limit for every authenticated request (1 token)."""
    _charge(db, key, settings, cost=1)
    return key.user


CurrentUser = Annotated[User, Depends(get_current_user)]


def charge_llm_request(db: DbSession, key: CurrentKey, settings: AppSettings) -> None:
    """The rest of an LLM request's cost (it also pays the 1 token every request pays). Charged
    before the work starts, so a refused request never reaches the model."""
    _charge(db, key, settings, cost=settings.rate_limit_llm_cost - 1)


LlmRateLimit = Depends(charge_llm_request)
