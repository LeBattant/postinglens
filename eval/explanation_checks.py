"""Checks in code for the judge's rubric rules that have an exact answer (ADR-020).

No grader is needed for these: whether an explanation contains "work_mode", or calls a 72 with a
missing required skill a "strong fit", is a fact. A proven violation caps the judge's grade at
what its own rubric says, so the judge cannot overlook it (finding F22: usefulness 5 for an
explanation the judge itself said uses internal terms).
"""

import re
from dataclasses import dataclass

from app.services.matching import Dimension, DimensionScore, MatchScores, SkillMatch
from app.services.requirements import LanguageRequirement, PostingRequirements, YearsOfExperience
from eval.judge import JudgeVerdict, Problem

# Field names a candidate would never write. Only names with an underscore: "languages" or
# "location" are ordinary words.
FIELD_NAMES = frozenset(
    name
    for model in (
        MatchScores,
        DimensionScore,
        SkillMatch,
        PostingRequirements,
        LanguageRequirement,
        YearsOfExperience,
    )
    for name in model.model_fields
    if "_" in name
) | frozenset(d.value for d in Dimension if "_" in d.value)

# The judge's rule (prompts/judge_v1.md): "strong" and the like need 80 and no missing required
# skill; a positive verdict below 50 overstates. Only the first sentence is checked: explain_v1
# puts the verdict there.
STRONG = frozenset({"strong", "excellent", "great", "perfect", "outstanding"})
POSITIVE = frozenset({"good", "solid", "decent"})
OTHER = frozenset({"moderate", "partial", "fair", "reasonable", "mixed", "limited", "weak", "poor"})

# The verdict is the word that describes the fit or match itself, and the first one counts:
# "a moderate fit: your experience is strong" is moderate, and so is "a moderate fit, with a
# strong match on Python" (finding F25). "a strong technical match" is about one part of the fit.
_WORDS = "|".join(sorted(STRONG | POSITIVE | OTHER))
VERDICT = re.compile(
    # "a strong overall fit", "a solid but not complete fit"; "not a strong fit" is no claim
    rf"(?<!not a )(?<!not an )\b(?P<before>{_WORDS})(?: but not \w+)?(?: overall)? (?:fit|match)\b"
    # "your overall fit for this role is very strong"
    rf"|\b(?:fit|match)\b[^.;:,]*? is (?:very |reasonably )?(?P<after>{_WORDS})\b",
    re.IGNORECASE,
)
MAX_SENTENCES = 5

# The rubric's grade for each proven problem: (faithfulness cap, usefulness cap).
ONE_INTERNAL_TERM = (5, 3)
SEVERAL_INTERNAL_TERMS = (5, 2)
VERDICT_MISMATCH = (3, 5)
TOO_LONG = (5, 4)


@dataclass(frozen=True, slots=True)
class Finding:
    problem: Problem
    evidence: str
    cap: tuple[int, int]  # (faithfulness, usefulness): the highest grade the rubric allows


@dataclass(frozen=True, slots=True)
class FinalGrades:
    faithfulness: int
    usefulness: int
    problems: list[Problem]  # the judge's and the code's, without duplicates


def sentences(text: str) -> list[str]:
    # A full stop followed by a capital: "8.2 years" and "Next.js" stay in one sentence.
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip()) if s]


def verdict_word(sentence: str) -> str | None:
    """The word that grades the overall fit, or None when the sentence gives only a number."""
    found = VERDICT.search(sentence)
    return (found["before"] or found["after"]) if found else None


def check(explanation: str, scores: MatchScores) -> list[Finding]:
    findings = []
    terms = sorted({t for t in re.findall(r"\b[a-z]+(?:_[a-z]+)+\b", explanation)} & FIELD_NAMES)
    if terms:
        findings.append(
            Finding(
                Problem.INTERNAL_TERMS,
                ", ".join(terms),
                SEVERAL_INTERNAL_TERMS if len(terms) > 1 else ONE_INTERNAL_TERM,
            )
        )
    parts = sentences(explanation)
    word = verdict_word(parts[0]) if parts else None
    reason = None
    if word and word.lower() in STRONG:
        if scores.overall < 80:
            reason = f"overall {scores.overall}"
        elif scores.missing_required:
            reason = f"missing required: {', '.join(scores.missing_required)}"
    elif word and word.lower() in POSITIVE and scores.overall < 50:
        reason = f"overall {scores.overall}"
    if reason:
        findings.append(
            Finding(Problem.VERDICT_MISMATCH, f'"{word}" with {reason}', VERDICT_MISMATCH)
        )
    if len(parts) > MAX_SENTENCES:
        findings.append(Finding(Problem.TOO_LONG, f"{len(parts)} sentences", TOO_LONG))
    return findings


def final_grades(verdict: JudgeVerdict, findings: list[Finding]) -> FinalGrades:
    """The judge's grades, lowered to the rubric's cap where code proves a problem. Never
    raised: the code checks a few rules only, the judge everything else."""
    faithfulness = min([verdict.faithfulness.score, *(f.cap[0] for f in findings)])
    usefulness = min([verdict.usefulness.score, *(f.cap[1] for f in findings)])
    problems = list(dict.fromkeys([*verdict.problems, *(f.problem for f in findings)]))
    return FinalGrades(faithfulness, usefulness, problems)
