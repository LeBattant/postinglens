"""Scoring one extraction against its gold labels, and summing scores over cases and runs.

Pure functions: no database, no model. The comparison rules are the ones in eval/LABELLING.md:

- Single values (title, location, ...) are an exact match after ignoring case and repeated
  whitespace. `null` is a value like any other: a gold `null` is only matched by `null`.
- `education` is compared leniently: both null, or both set and naming the same degree levels.
- Lists (skills, languages) get precision, recall and F1, micro-averaged: true and false
  positives are summed over all cases first, so a case with ten skills weighs more than one
  with two. Skill names are compared after the same normalization the matcher uses.
- A failed extraction counts as wrong on every field, so failures cannot improve a score.
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from statistics import fmean
from typing import Final

from app.services.requirements import LanguageRequirement, PostingRequirements
from app.services.skills import normalize_key

SCALAR_FIELDS: Final = (
    "title",
    "company",
    "location",
    "work_mode",
    "seniority",
    "years_of_experience",
    "education",
    "deadline",
)
# all_skills ignores which list a skill is in: the gap between it and the two lists shows how
# often a skill is found but filed wrongly (finding F3: "X or Y" put in required).
LIST_FIELDS: Final = ("required_skills", "nice_to_have_skills", "all_skills", "languages")
FAILED: Final = "(extraction failed)"

_DEGREE_LEVELS: Final = {
    "bachelor": re.compile(r"\bbachelor|\bb\.?(?:sc|a|s|eng)\b", re.IGNORECASE),
    "master": re.compile(r"\bmaster|\bm\.?(?:sc|a|s|eng)\b|\bmba\b", re.IGNORECASE),
    "phd": re.compile(r"\bph\.?d\b|\bdoctor", re.IGNORECASE),
}


@dataclass(frozen=True, slots=True)
class ScalarScore:
    correct: bool
    expected: str  # shown in the report
    got: str


@dataclass(frozen=True, slots=True)
class ListScore:
    missing: tuple[str, ...]  # in the gold labels, not in the extraction (false negatives)
    extra: tuple[str, ...]  # in the extraction, not in the gold labels (false positives)
    matched: int  # true positives

    @property
    def correct(self) -> bool:
        return not (self.missing or self.extra)


@dataclass(frozen=True, slots=True)
class CaseScore:
    scalars: dict[str, ScalarScore]
    lists: dict[str, ListScore]

    @property
    def wrong_fields(self) -> list[str]:
        return [f for f, s in self.scalars.items() if not s.correct] + [
            f for f, s in self.lists.items() if not s.correct and f != "all_skills"
        ]


@dataclass(frozen=True, slots=True)
class PRF:
    precision: float
    recall: float
    f1: float


@dataclass(frozen=True, slots=True)
class Spread:
    """One metric over several runs (finding F8: a single run says little)."""

    mean: float
    low: float
    high: float


def score_case(expected: PostingRequirements, got: PostingRequirements | None) -> CaseScore:
    if got is None:
        return CaseScore(
            scalars={
                f: ScalarScore(False, _show_field(expected, f), FAILED) for f in SCALAR_FIELDS
            },
            lists={
                f: ListScore(missing=tuple(_items(expected, f)), extra=(), matched=0)
                for f in LIST_FIELDS
            },
        )
    return CaseScore(
        scalars={f: _score_scalar(expected, got, f) for f in SCALAR_FIELDS},
        lists={f: _score_list(_items(expected, f), _items(got, f)) for f in LIST_FIELDS},
    )


def accuracy(scores: Iterable[ScalarScore]) -> float:
    results = [s.correct for s in scores]
    return sum(results) / len(results) if results else 1.0


def micro_prf(scores: Iterable[ListScore]) -> PRF:
    """Precision, recall and F1 over the summed counts.

    Nothing expected and nothing found counts as perfect (a sparse posting with no skills, read
    correctly). Something found where nothing was expected has precision 0, so F1 is 0.
    """
    tp = fp = fn = 0
    for s in scores:
        tp += s.matched
        fp += len(s.extra)
        fn += len(s.missing)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return PRF(precision, recall, f1)


def spread(values: Sequence[float]) -> Spread:
    return Spread(mean=fmean(values), low=min(values), high=max(values))


def degree_levels(text: str) -> frozenset[str]:
    return frozenset(level for level, pattern in _DEGREE_LEVELS.items() if pattern.search(text))


# --- comparison rules ----------------------------------------------------------------------


def _score_scalar(
    expected: PostingRequirements, got: PostingRequirements, field: str
) -> ScalarScore:
    want, have = _show_field(expected, field), _show_field(got, field)
    if field == "education":
        correct = _education_matches(expected.education, got.education)
    else:
        correct = normalize_key(want) == normalize_key(have)
    return ScalarScore(correct, want, have)


def _education_matches(expected: str | None, got: str | None) -> bool:
    # Free text, so an exact match would mostly measure wording. What matters to a candidate is
    # whether a degree is asked for and which one.
    if expected is None or got is None:
        return expected is got
    return degree_levels(expected) == degree_levels(got)


def _show_field(requirements: PostingRequirements, field: str) -> str:
    if field == "years_of_experience":
        years = requirements.years_of_experience
        if years.min is None and years.max is None:
            return "null"
        if years.max is None:
            return f"{years.min}+"
        # "?" keeps "up to 2" (min null) apart from "0-2" (min 0): the labels distinguish them.
        return f"{'?' if years.min is None else years.min}-{years.max}"
    value = getattr(requirements, field)
    return "null" if value is None else str(value)


def _items(requirements: PostingRequirements, field: str) -> list[str]:
    if field == "all_skills":
        return [*requirements.required_skills, *requirements.nice_to_have_skills]
    if field == "languages":
        return [_show_language(lang) for lang in requirements.languages]
    items: list[str] = getattr(requirements, field)
    return items


def _show_language(language: LanguageRequirement) -> str:
    # Name, level and required all have to match: "English C1" is not "English B2", and an
    # optional language must not be read as required (finding F4).
    level = f" {language.level}" if language.level else ""
    return f"{language.language}{level} ({'required' if language.required else 'optional'})"


def _score_list(expected: list[str], got: list[str]) -> ListScore:
    want = {normalize_key(s): s for s in expected}
    have = {normalize_key(s): s for s in got}
    return ListScore(
        missing=tuple(want[k] for k in want if k not in have),
        extra=tuple(have[k] for k in have if k not in want),
        matched=len(want.keys() & have.keys()),
    )
