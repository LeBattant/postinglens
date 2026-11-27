"""Candidate profiles: create from structured JSON or from text (structured by the LLM), read,
list. Every query is scoped to the owner."""

import logging
import uuid
from typing import Literal, get_args

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.db.models import LLMCallPurpose, Profile, User
from app.llm.client import LLMClient
from app.llm.prompts import load_prompt, wrap_cv
from app.llm.structured import output_schema, run_structured
from app.llm.tools import ToolContext, ToolRegistry
from app.llm.types import CallMeta, Message
from app.services.candidate_profile import CandidateProfile
from app.services.skills import clean_skill_list, normalize_skills

logger = logging.getLogger(__name__)

# Top-level keys of Profile.data, and the sections get_profile_section can read. A unit test
# checks they are exactly CandidateProfile's fields.
ProfileSection = Literal["summary", "skills", "experience", "education", "languages", "preferences"]
PROFILE_SECTIONS: tuple[str, ...] = get_args(ProfileSection)

DEFAULT_PROMPT = "profile_v1"
OUTPUT = output_schema("candidate_profile", CandidateProfile)
INVALID_DETAIL = "The model could not structure this profile. Please try again or send JSON."


def create_profile(
    db: Session, user: User, *, name: str, profile: CandidateProfile, raw_text: str | None = None
) -> Profile:
    row = Profile(
        user_id=user.id,
        name=name,
        data=normalize_profile(db, profile).model_dump(mode="json"),
        raw_text=raw_text,
    )
    db.add(row)
    db.commit()
    logger.info("profile created", extra={"profile_id": row.id, "from_text": raw_text is not None})
    return row


def create_profile_from_text(
    db: Session,
    llm: LLMClient,
    user: User,
    *,
    name: str,
    text: str,
    prompt_version: str = DEFAULT_PROMPT,
) -> Profile:
    """Structure free text (a pasted CV) with the LLM, then store it. Nothing is stored when the
    model fails: unlike extractions, there is no posting to attach a failed attempt to."""
    prompt = load_prompt(prompt_version)
    result = run_structured(
        ToolContext(db=db, user=user, llm=llm),
        CandidateProfile,
        [Message.system(prompt.text), Message.user(wrap_cv(text))],
        meta=CallMeta(LLMCallPurpose.PROFILE, prompt.version, user.id),
        output=OUTPUT,
        # No tools: skill names are normalized in code afterwards, and a tool round would add
        # seconds for nothing (ADR-012).
        tools=ToolRegistry(),
        max_tool_rounds=0,
        invalid_detail=INVALID_DETAIL,
    )
    return create_profile(db, user, name=name, profile=result.value, raw_text=text)


def get_profile(db: Session, user: User, profile_id: uuid.UUID) -> Profile:
    profile = db.scalar(select(Profile).where(Profile.id == profile_id, Profile.user_id == user.id))
    if profile is None:
        raise NotFoundError("Profile not found.")
    return profile


def list_profiles(db: Session, user: User, *, limit: int, offset: int) -> tuple[list[Profile], int]:
    owned = Profile.user_id == user.id
    total = db.scalar(select(func.count()).select_from(Profile).where(owned)) or 0
    rows = db.scalars(
        select(Profile)
        .where(owned)
        .order_by(Profile.created_at.desc(), Profile.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return list(rows), total


def normalize_profile(db: Session, profile: CandidateProfile) -> CandidateProfile:
    """Canonical skill names everywhere, so matching compares like with like. Every skill used in
    a job is also in the top-level list."""
    job_skills = [skill for job in profile.experience for skill in job.skills]
    canonical = normalize_skills(db, [*profile.skills, *job_skills])
    experience = [
        job.model_copy(update={"skills": clean_skill_list(job.skills, canonical)})
        for job in profile.experience
    ]
    skills = clean_skill_list([*profile.skills, *job_skills], canonical)
    return profile.model_copy(update={"skills": skills, "experience": experience})
