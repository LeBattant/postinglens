import pytest

from app.services.seed import alias_rows
from app.services.seed_data import SKILL_ALIASES
from app.services.skills import normalize_key


def test_alias_rows_are_unique_and_normalized() -> None:
    rows = alias_rows()

    aliases = [r["alias"] for r in rows]
    assert len(aliases) == len(set(aliases))
    assert all(a == normalize_key(a) for a in aliases)


def test_every_canonical_name_maps_to_itself() -> None:
    by_alias = {r["alias"]: r["canonical"] for r in alias_rows()}

    for canonical in SKILL_ALIASES:
        assert by_alias[normalize_key(canonical)] == canonical


def test_the_first_live_extraction_cases_are_covered() -> None:
    # Finding 1 (roadmap): "Postgres" and "k8s" came back unnormalized from a real extraction.
    by_alias = {r["alias"]: r["canonical"] for r in alias_rows()}

    assert by_alias["postgres"] == "PostgreSQL"
    assert by_alias["k8s"] == "Kubernetes"
    assert by_alias["lambda"] == "AWS Lambda"  # services stay separate from "AWS" (finding 5)


def test_ambiguous_aliases_are_left_out() -> None:
    by_alias = {r["alias"] for r in alias_rows()}

    assert "tf" not in by_alias  # Terraform or TensorFlow
    assert "es" not in by_alias  # Elasticsearch or ES modules


def test_an_alias_under_two_skills_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.services.seed.SKILL_ALIASES", {"Terraform": ["tf"], "TensorFlow": ["TF "]}
    )

    with pytest.raises(ValueError, match="maps to both 'Terraform' and 'TensorFlow'"):
        alias_rows()


def test_implications_use_canonical_names() -> None:
    from app.services.seed_data import SKILL_IMPLIES

    for skill, implied in SKILL_IMPLIES.items():
        assert skill in SKILL_ALIASES, skill
        for name in implied:
            assert name in SKILL_ALIASES, f"{skill} -> {name}"
            assert name != skill
