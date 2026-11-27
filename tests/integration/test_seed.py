from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.db.models import SkillAlias, User
from app.services.seed import DEMO_USER, alias_rows, seed, seed_skill_aliases
from app.services.skills import normalize_skills


def test_seeding_twice_writes_once(db: Session) -> None:
    total = len(alias_rows())

    assert seed_skill_aliases(db) == (total, total)
    assert seed_skill_aliases(db) == (0, total)  # nothing changed, nothing written
    assert db.scalar(select(func.count()).select_from(SkillAlias)) == total


def test_seeding_fixes_a_changed_mapping(db: Session) -> None:
    seed_skill_aliases(db)
    db.execute(update(SkillAlias).where(SkillAlias.alias == "k8s").values(canonical="Kubectl"))

    written, _ = seed_skill_aliases(db)

    assert written == 1
    assert db.scalar(select(SkillAlias.canonical).where(SkillAlias.alias == "k8s")) == "Kubernetes"


def test_seeding_keeps_aliases_added_by_hand(db: Session) -> None:
    db.add(SkillAlias(alias="pgsql", canonical="PostgreSQL"))
    db.flush()

    seed_skill_aliases(db)

    assert (
        db.scalar(select(SkillAlias.canonical).where(SkillAlias.alias == "pgsql")) == "PostgreSQL"
    )


def test_after_seeding_the_live_extraction_skills_normalize(db: Session) -> None:
    seed_skill_aliases(db)

    # The skills from the first real extraction of scripts/samples/backend_engineer.txt.
    assert normalize_skills(
        db, ["Postgres", "k8s", "Lambda", "SQS", "Event-driven architectures"]
    ) == {
        "Postgres": "PostgreSQL",
        "k8s": "Kubernetes",
        "Lambda": "AWS Lambda",
        "SQS": "Amazon SQS",
        "Event-driven architectures": "Event-driven architecture",
    }


def test_demo_user_is_created_once(db: Session) -> None:
    first = seed(db, demo_user=True)
    second = seed(db, demo_user=True)

    assert first.demo_key is not None and first.demo_key.startswith("pl_")
    assert second.demo_key is None
    assert db.scalar(select(func.count()).select_from(User).where(User.name == DEMO_USER)) == 1


def test_no_demo_user_unless_asked(db: Session) -> None:
    assert seed(db, demo_user=False).demo_key is None
    assert db.scalar(select(User).where(User.name == DEMO_USER)) is None
