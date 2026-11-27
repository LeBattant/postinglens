"""Candidate profiles. Creating and listing them comes in step 2.1; this is the read path the
get_profile_section tool needs."""

import uuid
from typing import Literal, get_args

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.models import Profile, User

# Top-level keys of Profile.data. The profile schema in step 2.1 must use exactly these.
ProfileSection = Literal["summary", "skills", "experience", "education", "languages", "preferences"]
PROFILE_SECTIONS: tuple[str, ...] = get_args(ProfileSection)


def get_profile(db: Session, user: User, profile_id: uuid.UUID) -> Profile:
    profile = db.scalar(select(Profile).where(Profile.id == profile_id, Profile.user_id == user.id))
    if profile is None:
        raise NotFoundError("Profile not found.")
    return profile
