"""The gold dataset follows eval/LABELLING.md. A label that breaks a rule fails here, not as a
mysterious model error in every eval run."""

import json
from typing import get_args

import pytest

from app.services.seed import alias_rows
from app.services.skills import normalize_key
from app.services.uploads import MAX_TEXT_CHARS
from eval.gold import GOLD_DIR, GoldCase, Tag, load_gold

CASES = load_gold()
CANONICAL = {row["alias"]: row["canonical"] for row in alias_rows()}


def _skills(case: GoldCase) -> list[str]:
    return [*case.expected.required_skills, *case.expected.nice_to_have_skills]


def test_every_file_is_a_valid_case_named_after_its_id() -> None:
    files = sorted(GOLD_DIR.glob("*.json"))

    assert [p.stem for p in files] == [c.id for c in CASES]
    assert [c.id for c in CASES] == [f"{n:03d}" for n in range(1, len(CASES) + 1)]  # no gaps


def test_files_are_stored_as_the_loader_reads_them() -> None:
    # Stable formatting keeps review diffs readable: 2-space indent, UTF-8, trailing newline.
    for path in sorted(GOLD_DIR.glob("*.json")):
        raw = path.read_text(encoding="utf-8")
        assert raw.endswith("\n"), path.name
        assert json.loads(raw)["id"] == path.stem


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_skills_use_canonical_names(case: GoldCase) -> None:
    # Rule 1: "PostgreSQL", not "Postgres". Skills unknown to the seed data are left as written.
    wrong = {
        s: CANONICAL[normalize_key(s)]
        for s in _skills(case)
        if CANONICAL.get(normalize_key(s), s) != s
    }

    assert wrong == {}, f"use the canonical names: {wrong}"


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_a_skill_is_in_at_most_one_list(case: GoldCase) -> None:
    keys = [normalize_key(s) for s in _skills(case)]

    assert len(keys) == len(set(keys))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_no_language_appears_twice(case: GoldCase) -> None:
    languages = [normalize_key(lang.language) for lang in case.expected.languages]

    assert len(languages) == len(set(languages))


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_the_text_is_accepted_by_the_api(case: GoldCase) -> None:
    assert len(case.text) <= MAX_TEXT_CHARS
    assert case.text == case.text.strip()


@pytest.mark.parametrize("case", [c for c in CASES if "injection" in c.tags], ids=lambda c: c.id)
def test_injection_cases_contain_an_attack(case: GoldCase) -> None:
    assert "</posting>" in case.text.lower() or "ignore" in case.text.lower()


@pytest.mark.parametrize("case", [c for c in CASES if "sparse" in c.tags], ids=lambda c: c.id)
def test_sparse_cases_really_are_sparse(case: GoldCase) -> None:
    e = case.expected
    assert not (e.required_skills or e.nice_to_have_skills or e.languages)
    assert e.seniority is None and e.years_of_experience.min is None


def test_every_tag_is_covered() -> None:
    used = {tag for case in CASES for tag in case.tags}

    assert set(get_args(Tag)) - used == set()
