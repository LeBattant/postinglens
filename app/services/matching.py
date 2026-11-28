"""Deterministic match scoring: a posting's requirements against a candidate profile (ADR-014).

Pure functions: no database, no LLM. The same inputs always give the same scores, every rule can
be unit-tested, and the LLM only explains the result afterwards (it never decides it).
"""

import enum
from collections.abc import Iterable, Mapping
from datetime import date

from pydantic import BaseModel, Field

from app.services.candidate_profile import CandidateProfile, WorkExperience
from app.services.requirements import PostingRequirements, Seniority, WorkMode
from app.services.seed_data import SKILL_IMPLIES
from app.services.skills import normalize_key

SENIORITY_ORDER = list(Seniority)

# Location preferences too broad to compare by text (finding F12). Compared after normalize_key.
BROAD_REGIONS = frozenset(
    {
        "europe", "eu", "european union", "emea", "dach", "benelux", "nordics", "scandinavia",
        "north america", "south america", "latin america", "latam", "americas",
        "asia", "apac", "asia pacific", "middle east", "africa", "oceania",
        "worldwide", "anywhere", "global", "remote",
    }
)  # fmt: skip


class Dimension(enum.StrEnum):
    REQUIRED_SKILLS = "required_skills"
    NICE_TO_HAVE_SKILLS = "nice_to_have_skills"
    EXPERIENCE = "experience"
    LANGUAGES = "languages"
    WORK_MODE = "work_mode"
    LOCATION = "location"
    SENIORITY = "seniority"


# Relative importance. Dimensions that do not apply (score None) are left out and the rest are
# re-weighted, so a posting that says nothing about location is not scored on it.
WEIGHTS: dict[Dimension, float] = {
    Dimension.REQUIRED_SKILLS: 0.40,
    Dimension.EXPERIENCE: 0.15,
    Dimension.LANGUAGES: 0.15,
    Dimension.NICE_TO_HAVE_SKILLS: 0.10,
    Dimension.WORK_MODE: 0.10,
    Dimension.LOCATION: 0.05,
    Dimension.SENIORITY: 0.05,
}


class DimensionScore(BaseModel):
    dimension: Dimension
    score: float | None = Field(description="0 to 1, or null when it does not apply.")
    weight: float
    detail: str


class SkillMatch(BaseModel):
    skill: str  # as the posting names it
    via: str | None  # the candidate skill that implies it (Amazon S3 -> AWS), if not direct


class MatchScores(BaseModel):
    overall: int = Field(ge=0, le=100, description="Weighted mean of the dimensions that apply.")
    dimensions: list[DimensionScore]
    matched_required: list[SkillMatch]
    missing_required: list[str]
    matched_nice_to_have: list[SkillMatch]
    missing_nice_to_have: list[str]
    candidate_years: float = Field(description="Years of experience, overlapping jobs merged.")
    matched_languages: list[str]
    missing_languages: list[str]  # required ones only; optional languages never count against


def score_match(
    requirements: PostingRequirements, profile: CandidateProfile, *, today: date
) -> MatchScores:
    """`today` is a parameter (not date.today()) so results are reproducible and testable."""
    skills = candidate_skills(profile.skills)
    matched_required, missing_required = _match_skills(requirements.required_skills, skills)
    matched_nice, missing_nice = _match_skills(requirements.nice_to_have_skills, skills)
    years = experience_years(profile.experience, today=today)
    matched_languages, missing_languages = _match_languages(requirements, profile)

    dimensions = [
        _skills_dimension(Dimension.REQUIRED_SKILLS, matched_required, missing_required),
        _skills_dimension(Dimension.NICE_TO_HAVE_SKILLS, matched_nice, missing_nice),
        _experience_dimension(requirements, years),
        _languages_dimension(matched_languages, missing_languages),
        _work_mode_dimension(requirements, profile),
        _location_dimension(requirements, profile),
        _seniority_dimension(requirements, profile),
    ]
    return MatchScores(
        overall=_overall(dimensions),
        dimensions=dimensions,
        matched_required=matched_required,
        missing_required=missing_required,
        matched_nice_to_have=matched_nice,
        missing_nice_to_have=missing_nice,
        candidate_years=years,
        matched_languages=matched_languages,
        missing_languages=missing_languages,
    )


# --- skills ---------------------------------------------------------------------------------


def candidate_skills(
    names: Iterable[str], implies: Mapping[str, list[str]] = SKILL_IMPLIES
) -> dict[str, str | None]:
    """Normalized skill -> None if the candidate has it directly, or the skill that implies it.

    Implications are followed transitively (Next.js -> React -> JavaScript) and in one direction.
    """
    by_key = {normalize_key(k): v for k, v in implies.items()}
    result: dict[str, str | None] = {normalize_key(name): None for name in names}
    queue = [(name, name) for name in names]
    while queue:
        source, current = queue.pop()
        for implied in by_key.get(normalize_key(current), []):
            key = normalize_key(implied)
            if key not in result:
                result[key] = source  # credit the skill the candidate actually listed
                queue.append((source, implied))
    return result


def _match_skills(
    wanted: list[str], have: dict[str, str | None]
) -> tuple[list[SkillMatch], list[str]]:
    matched, missing = [], []
    for skill in wanted:
        key = normalize_key(skill)
        if key in have:
            matched.append(SkillMatch(skill=skill, via=have[key]))
        else:
            missing.append(skill)
    return matched, missing


def _skills_dimension(
    dimension: Dimension, matched: list[SkillMatch], missing: list[str]
) -> DimensionScore:
    total = len(matched) + len(missing)
    if total == 0:
        return _dim(dimension, None, "The posting lists none.")
    return _dim(dimension, len(matched) / total, f"{len(matched)} of {total} skills.")


# --- experience -----------------------------------------------------------------------------


def experience_years(jobs: Iterable[WorkExperience], *, today: date) -> float:
    """Total years of work, with overlapping jobs merged (finding F9): two jobs held in the same
    year count that year once. A job without a start is skipped (its length is unknown); a job
    without an end runs until `today` (the profile prompt uses null for the current job)."""
    now = today.year * 12 + today.month - 1
    periods = sorted(
        (_month(job.start), _month(job.end) if job.end else now)
        for job in jobs
        if job.start is not None
    )
    months = 0
    current: tuple[int, int] | None = None
    for start, end in periods:
        end = min(end, now)
        if start > end:
            continue  # starts in the future
        if current and start <= current[1] + 1:
            current = (current[0], max(current[1], end))
        else:
            if current:
                months += current[1] - current[0] + 1
            current = (start, end)
    if current:
        months += current[1] - current[0] + 1
    return round(months / 12, 1)


def _month(year_month: str) -> int:
    year, month = year_month.split("-")
    return int(year) * 12 + int(month) - 1


def _experience_dimension(requirements: PostingRequirements, years: float) -> DimensionScore:
    wanted = requirements.years_of_experience.min
    if wanted is None or wanted == 0:
        return _dim(Dimension.EXPERIENCE, None, "The posting asks for no minimum.")
    # More than the maximum is not penalized: "2-4 years" rarely means "not 6".
    score = min(years / wanted, 1.0)
    return _dim(Dimension.EXPERIENCE, score, f"{years:g} of {wanted}+ years.")


# --- languages ------------------------------------------------------------------------------


def _match_languages(
    requirements: PostingRequirements, profile: CandidateProfile
) -> tuple[list[str], list[str]]:
    """Required languages only (finding F4): an optional language the candidate lacks is not a gap.

    Levels are not compared: they are free text ("C1", "fluent", "native") with no reliable
    common scale. A known limitation, noted in ADR-014.
    """
    spoken = {normalize_key(lang.language) for lang in profile.languages}
    matched: list[str] = []
    missing: list[str] = []
    for lang in requirements.languages:
        if not lang.required:
            continue
        (matched if normalize_key(lang.language) in spoken else missing).append(lang.language)
    return matched, missing


def _languages_dimension(matched: list[str], missing: list[str]) -> DimensionScore:
    total = len(matched) + len(missing)
    if total == 0:
        return _dim(Dimension.LANGUAGES, None, "No required languages.")
    return _dim(Dimension.LANGUAGES, len(matched) / total, f"{len(matched)} of {total} languages.")


# --- work mode, location, seniority ---------------------------------------------------------


def _work_mode_dimension(
    requirements: PostingRequirements, profile: CandidateProfile
) -> DimensionScore:
    wanted = profile.preferences.work_modes
    if requirements.work_mode is None or not wanted:
        return _dim(Dimension.WORK_MODE, None, "Not stated on both sides.")
    ok = requirements.work_mode in wanted
    return _dim(
        Dimension.WORK_MODE,
        1.0 if ok else 0.0,
        f"{requirements.work_mode.value}; the candidate wants {_join(w.value for w in wanted)}.",
    )


def _location_dimension(
    requirements: PostingRequirements, profile: CandidateProfile
) -> DimensionScore:
    places = profile.preferences.locations
    if requirements.work_mode is WorkMode.REMOTE:
        return _dim(Dimension.LOCATION, None, "Remote role.")
    if requirements.location is None or not places:
        return _dim(Dimension.LOCATION, None, "Not stated on both sides.")
    # Simple text overlap ("Amsterdam" in "Amsterdam, Netherlands"). No geography: a candidate
    # who wants "Netherlands" does not match "Utrecht". A known limitation (ADR-014).
    posting = normalize_key(requirements.location)
    regions = [p for p in places if normalize_key(p) in BROAD_REGIONS]
    specific = [p for p in places if normalize_key(p) not in BROAD_REGIONS]
    if any(normalize_key(p) in posting or posting in normalize_key(p) for p in specific):
        return _dim(Dimension.LOCATION, 1.0, f"{requirements.location}.")
    if regions:
        # Finding F12: "Europe" vs "Amsterdam" scored 0 and was explained as "not met". Without
        # geography the code cannot tell whether the job is inside the region, so it does not
        # score location rather than score it wrongly.
        return _dim(
            Dimension.LOCATION,
            None,
            f"The candidate names a region ({_join(regions)}); not compared with "
            f"{requirements.location}.",
        )
    return _dim(Dimension.LOCATION, 0.0, f"{requirements.location}.")


def _seniority_dimension(
    requirements: PostingRequirements, profile: CandidateProfile
) -> DimensionScore:
    wanted = profile.preferences.seniority
    if requirements.seniority is None or not wanted:
        return _dim(Dimension.SENIORITY, None, "Not stated on both sides.")
    distance = min(
        abs(SENIORITY_ORDER.index(requirements.seniority) - SENIORITY_ORDER.index(level))
        for level in wanted
    )
    score = {0: 1.0, 1: 0.5}.get(distance, 0.0)  # one level off (mid vs senior) is half a match
    return _dim(Dimension.SENIORITY, score, f"{requirements.seniority.value}.")


def _join(values: Iterable[str]) -> str:
    return ", ".join(values)


# --- overall --------------------------------------------------------------------------------


def _dim(dimension: Dimension, score: float | None, detail: str) -> DimensionScore:
    rounded = None if score is None else round(score, 3)
    return DimensionScore(
        dimension=dimension, score=rounded, weight=WEIGHTS[dimension], detail=detail
    )


def _overall(dimensions: list[DimensionScore]) -> int:
    scored = [d for d in dimensions if d.score is not None]
    if not scored:
        return 0
    total_weight = sum(d.weight for d in scored)
    return round(100 * sum(d.weight * (d.score or 0.0) for d in scored) / total_weight)
