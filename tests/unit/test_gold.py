"""The gold dataset and the held-out set follow eval/LABELLING.md. A label that breaks a rule fails
here, not as a mysterious model error in every eval run."""

import json
from pathlib import Path
from typing import get_args

import pytest

from app.services.seed import alias_rows
from app.services.skills import normalize_key
from app.services.uploads import MAX_TEXT_CHARS
from eval.gold import GOLD_DIR, HOLDOUT_DIR, GoldCase, Tag, load_gold

GOLD = load_gold()
HOLDOUT = load_gold(HOLDOUT_DIR)
CASES = [*GOLD, *HOLDOUT]
CANONICAL = {row["alias"]: row["canonical"] for row in alias_rows()}


def _skills(case: GoldCase) -> list[str]:
    return [*case.expected.required_skills, *case.expected.nice_to_have_skills]


@pytest.mark.parametrize(
    ("directory", "cases", "first"), [(GOLD_DIR, GOLD, 1), (HOLDOUT_DIR, HOLDOUT, 101)]
)
def test_every_file_is_a_valid_case_named_after_its_id(
    directory: Path, cases: list[GoldCase], first: int
) -> None:
    files = sorted(directory.glob("*.json"))

    assert cases
    assert [p.stem for p in files] == [c.id for c in cases]
    assert [c.id for c in cases] == [f"{first + n:03d}" for n in range(len(cases))]  # no gaps
    assert {c.held_out for c in cases} == {directory == HOLDOUT_DIR}


def test_the_held_out_set_shares_no_posting_with_the_gold_set() -> None:
    for field in ("title", "company"):
        gold = {getattr(c.expected, field) for c in GOLD} - {None}
        holdout = {getattr(c.expected, field) for c in HOLDOUT} - {None}
        assert gold & holdout == set(), field


def test_files_are_stored_as_the_loader_reads_them() -> None:
    # Stable formatting keeps review diffs readable: 2-space indent, UTF-8, trailing newline.
    for path in sorted([*GOLD_DIR.glob("*.json"), *HOLDOUT_DIR.glob("*.json")]):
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
    used = {tag for case in GOLD for tag in case.tags}

    assert set(get_args(Tag)) - used == set()
