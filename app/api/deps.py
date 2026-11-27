"""Shared FastAPI dependencies. Routes use the aliases: `db: DbSession`, `user: CurrentUser`."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AuthenticationError
from app.core.security import hash_api_key
from app.db.models import ApiKey, User
from app.db.session import get_db

DbSession = Annotated[Session, Depends(get_db)]

# auto_error=False: a missing key goes through our handler (problem+json 401), not FastAPI's 403.
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False, description="Your API key.")

# Writing last_used_at on every request would turn every read into a write.
LAST_USED_RESOLUTION = timedelta(minutes=5)


def get_current_user(
    db: DbSession, api_key: Annotated[str | None, Security(api_key_header)]
) -> User:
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

    return key.user


CurrentUser = Annotated[User, Depends(get_current_user)]
