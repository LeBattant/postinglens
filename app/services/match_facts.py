"""What an explanation has to get right, decided in code (ADR-014): the verdict word, and which
gaps come first. Pure functions on the scores; the LLM writes the text around them.

The prompt alone did not hold: with the rules written out, `gpt-5.4-mini` still called a match
with a missing required skill "strong", and said that the job title names a skill it does not.

Used by `explain_v2`, which is not the default (ADR-033).
"""

import re

from pydantic import BaseModel

from app.services.matching import Dimension, MatchScores, candidate_skills
from app.services.requirements import PostingRequirements
from app.services.skills import normalize_key

MAX_NAMED_SKILLS = 3

# Dimensions with one value per side, in the words a candidate would use.
PRACTICAL = {
    Dimension.EXPERIENCE: "years of experience",
    Dimension.WORK_MODE: "work mode",
    Dimension.LOCATION: "place",
    Dimension.SENIORITY: "level",
}


# Field names without underscores, so that a copied one does not read as an internal term.
class Gap(BaseModel):
    name: str
    kind: str  # "required skill", "required language" or "optional skill"
    reason: str | None  # why it comes before the others; None: the posting does not say


class Mismatch(BaseModel):
    about: str
    detail: str


class MatchFacts(BaseModel):
    verdict: str | None  # None: nothing could be compared
    gaps: list[Gap]  # the most important first
    others: int  # missing required skills named neither in `gaps` nor in a reason
    mismatches: list[Mismatch]


def match_facts(requirements: PostingRequirements, scores: MatchScores) -> MatchFacts:
    skills = _ranked(requirements.title, scores.missing_required)
    gaps = skills[:MAX_NAMED_SKILLS]
    gaps += [
        Gap(name=name, kind="required language", reason=None) for name in scores.missing_languages
    ]
    if not gaps:  # an optional skill is worth a word only when nothing required is missing
        gaps = [
            Gap(name=name, kind="optional skill", reason=None)
            for name in scores.missing_nice_to_have[:MAX_NAMED_SKILLS]
        ]
    return MatchFacts(
        verdict=verdict(scores),
        gaps=gaps,
        others=max(0, len(skills) - MAX_NAMED_SKILLS),
        mismatches=[
            Mismatch(about=PRACTICAL[d.dimension], detail=d.detail)
            for d in scores.dimensions
            if d.dimension in PRACTICAL and d.score is not None and d.score < 1
        ],
    )


def verdict(scores: MatchScores) -> str | None:
    """The same limits as the judge's rubric (prompts/judge_v2.md): "strong" needs 80 and no
    missing required skill, and nothing below 50 is positive."""
    if all(d.score is None for d in scores.dimensions):
        return None
    if scores.overall < 50:
        return "a limited fit"
    if scores.overall < 65 or len(scores.missing_required) > len(scores.matched_required):
        return "a moderate fit"
    if scores.overall < 80 or scores.missing_required:
        return "a good fit"
    return "a strong fit"


def _ranked(title: str | None, missing: list[str]) -> list[Gap]:
    """Skills the title names, then platforms whose services are missing too (the one with the
    most first), then the rest in the posting's order, services last. A service that a platform's
    reason names is left out: it would be named twice."""
    named = [s for s in missing if title and _names(title, s)]
    services = {
        platform: [s for s in missing if s != platform and _belongs_to(s, platform)]
        for platform in missing
    }
    platforms = sorted(
        (s for s in missing if services[s] and s not in named), key=lambda s: -len(services[s])
    )
    in_reasons = {s for platform in platforms for s in services[platform][:2]}
    first = [*named, *platforms]
    rest = [s for s in missing if s not in first and s not in in_reasons]
    rest.sort(key=lambda s: any(s in services[platform] for platform in platforms))

    def reason(skill: str) -> str | None:
        if skill in named:
            return "the job title names it"
        if skill in platforms:
            two = services[skill][:2]
            return f"{' and '.join(two)} {'belong' if len(two) > 1 else 'belongs'} to it"
        return None

    return [Gap(name=s, kind="required skill", reason=reason(s)) for s in [*first, *rest]]


def _belongs_to(skill: str, platform: str) -> bool:
    return normalize_key(platform) in candidate_skills([skill])


def _names(title: str, skill: str) -> bool:
    # Not \b, which would find "C" in "C#" and nothing in "C++ Developer".
    pattern = rf"(?<![\w.+#]){re.escape(skill)}(?![\w+#])"
    return re.search(pattern, title, re.IGNORECASE) is not None
