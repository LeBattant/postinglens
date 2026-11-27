"""Skill name normalization, e.g. "Postgres" -> "PostgreSQL".

Used by the lookup_skill_aliases tool during extraction, and by the eval harness so that skill
lists are compared after the same normalization.
"""

from collections.abc import Iterable

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import SkillAlias


def normalize_key(name: str) -> str:
    return " ".join(name.split()).lower()  # case- and whitespace-insensitive


def normalize_skills(db: Session, names: Iterable[str]) -> dict[str, str | None]:
    """Map each name to its canonical form, or None when the skill is unknown.

    A name that already is a canonical form ("postgresql") maps to itself ("PostgreSQL").
    """
    keys = {name: normalize_key(name) for name in names if name.strip()}
    if not keys:
        return {}
    wanted = set(keys.values())
    by_alias = {
        alias: canonical
        for alias, canonical in db.execute(
            select(SkillAlias.alias, SkillAlias.canonical).where(SkillAlias.alias.in_(wanted))
        )
    }
    by_canonical = {
        canonical.lower(): canonical
        for canonical in db.scalars(
            select(SkillAlias.canonical)
            .where(func.lower(SkillAlias.canonical).in_(wanted))
            .distinct()
        )
    }
    return {name: by_alias.get(key) or by_canonical.get(key) for name, key in keys.items()}
