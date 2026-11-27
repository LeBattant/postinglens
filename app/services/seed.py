"""Idempotent seeding: safe to run on every deploy (step 3.4 runs it after migrations)."""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import SkillAlias, User
from app.services.api_keys import create_user_with_key
from app.services.seed_data import SKILL_ALIASES
from app.services.skills import normalize_key

DEMO_USER = "Demo user"


@dataclass(frozen=True, slots=True)
class SeedResult:
    aliases_written: int  # inserted or updated
    aliases_total: int
    demo_key: str | None  # only when the demo user was created now; the key cannot be shown later


def alias_rows() -> list[dict[str, str]]:
    """(alias, canonical) rows. The canonical name is included too: storing it as an alias costs
    nothing and keeps lookups to one table scan."""
    rows: dict[str, str] = {}
    for canonical, aliases in SKILL_ALIASES.items():
        for alias in [canonical, *aliases]:
            key = normalize_key(alias)
            if rows.get(key, canonical) != canonical:
                raise ValueError(f"alias {alias!r} maps to both {rows[key]!r} and {canonical!r}")
            rows[key] = canonical
    return [{"alias": alias, "canonical": canonical} for alias, canonical in rows.items()]


def seed_skill_aliases(db: Session) -> tuple[int, int]:
    """Insert new aliases and fix changed ones. Returns (rows written, rows in the seed data).

    Aliases removed from the seed data are left in the table: other rows may have been added by
    hand, and deleting is a decision, not a side effect of seeding.
    """
    rows = alias_rows()
    statement = insert(SkillAlias).values(rows)
    statement = statement.on_conflict_do_update(
        index_elements=[SkillAlias.alias],
        set_={"canonical": statement.excluded.canonical},
        where=SkillAlias.canonical != statement.excluded.canonical,  # skip unchanged rows
    )
    # RETURNING lists only rows actually inserted or updated (the WHERE skips unchanged ones).
    written = len(db.execute(statement.returning(SkillAlias.alias)).all())
    db.commit()
    return written, len(rows)


def seed(db: Session, *, demo_user: bool) -> SeedResult:
    written, total = seed_skill_aliases(db)
    demo_key = None
    if demo_user and db.scalar(select(User).where(User.name == DEMO_USER)) is None:
        _, demo_key = create_user_with_key(db, name=DEMO_USER, key_name="demo")
    return SeedResult(aliases_written=written, aliases_total=total, demo_key=demo_key)
