"""Deterministic scoring rules, one finding or dimension at a time."""

from datetime import date
from typing import Any

import pytest

from app.services.candidate_profile import CandidateProfile, WorkExperience
from app.services.matching import (
    WEIGHTS,
    Dimension,
    candidate_skills,
    experience_years,
    score_match,
)
from app.services.requirements import PostingRequirements

TODAY = date(2026, 11, 27)


def posting(**overrides: Any) -> PostingRequirements:
    data: dict[str, Any] = {
        "title": "Backend Engineer",
        "company": "Acme",
        "location": "Amsterdam, Netherlands",
        "work_mode": "hybrid",
        "seniority": "senior",
        "required_skills": ["Python", "PostgreSQL", "AWS"],
        "nice_to_have_skills": ["Kubernetes"],
        "years_of_experience": {"min": 5, "max": None},
        "education": None,
        "languages": [
            {"language": "English", "level": "fluent", "required": True},
            {"language": "Dutch", "level": None, "required": False},
        ],
        "deadline": None,
    }
    data.update(overrides)
    return PostingRequirements.model_validate(data)


def job(start: str | None, end: str | None, skills: list[str] | None = None) -> dict[str, Any]:
    return {
        "title": "Dev",
        "company": None,
        "start": start,
        "end": end,
        "skills": skills or [],
        "summary": None,
    }


def candidate(**overrides: Any) -> CandidateProfile:
    data: dict[str, Any] = {
        "summary": None,
        "skills": ["Python", "PostgreSQL", "Amazon S3"],
        "experience": [job("2020-01", None)],
        "education": [],
        "languages": [{"language": "English", "level": "C1"}],
        "preferences": {
            "work_modes": ["hybrid", "remote"],
            "locations": ["Amsterdam"],
            "titles": [],
            "seniority": ["senior"],
        },
    }
    data.update(overrides)
    return CandidateProfile.model_validate(data)


def dim(scores: Any, dimension: Dimension) -> Any:
    return next(d for d in scores.dimensions if d.dimension == dimension)


# --- skills (F10: implied skills) ----------------------------------------------------------


def test_an_aws_service_counts_as_aws() -> None:
    scores = score_match(posting(), candidate(), today=TODAY)

    assert [(m.skill, m.via) for m in scores.matched_required] == [
        ("Python", None),
        ("PostgreSQL", None),
        ("AWS", "Amazon S3"),  # F10: the profile lists only the service
    ]
    assert scores.missing_required == []
    assert dim(scores, Dimension.REQUIRED_SKILLS).score == 1.0


def test_implications_are_transitive_and_one_way() -> None:
    have = candidate_skills(["Next.js"])

    assert have["react"] == "Next.js"
    assert have["javascript"] == "Next.js"  # Next.js -> React -> JavaScript
    assert "next.js" not in candidate_skills(["JavaScript"])  # never the other way round


def test_skill_names_compare_case_and_space_insensitively() -> None:
    scores = score_match(
        posting(required_skills=[" python ", "POSTGRESQL"]), candidate(), today=TODAY
    )

    assert scores.missing_required == []


def test_missing_skills_are_listed_and_scored() -> None:
    scores = score_match(
        posting(required_skills=["Python", "Go", "Rust", "Kafka"]), candidate(), today=TODAY
    )

    assert scores.missing_required == ["Go", "Rust", "Kafka"]
    assert dim(scores, Dimension.REQUIRED_SKILLS).score == 0.25
    assert dim(scores, Dimension.NICE_TO_HAVE_SKILLS).score == 0.0  # Kubernetes missing


def test_a_posting_without_skills_does_not_score_them() -> None:
    scores = score_match(
        posting(required_skills=[], nice_to_have_skills=[]), candidate(), today=TODAY
    )

    assert dim(scores, Dimension.REQUIRED_SKILLS).score is None
    assert dim(scores, Dimension.NICE_TO_HAVE_SKILLS).score is None


# --- experience (F9: overlapping jobs) -----------------------------------------------------


def test_overlapping_jobs_are_merged_not_summed() -> None:
    # F9: the year-only rule made "2018 to 2019" end in 2019-12, while the next job starts in
    # 2019-01. Summing would give 2 + 3.2 = 5.2 years; it is 4.2.
    jobs = [job("2018-01", "2019-12"), job("2019-01", "2022-02")]

    years = experience_years([WorkExperience.model_validate(j) for j in jobs], today=TODAY)

    assert years == 4.2


def test_current_job_runs_until_today_and_gaps_are_not_counted() -> None:
    jobs = [job("2015-01", "2015-12"), job("2026-01", None)]  # 12 months, gap, then 11 months

    assert experience_years([WorkExperience.model_validate(j) for j in jobs], today=TODAY) == 1.9


def test_jobs_without_a_start_or_in_the_future_are_ignored() -> None:
    jobs = [job(None, "2020-01"), job("2030-01", None), job("2024-01", "2024-12")]

    assert experience_years([WorkExperience.model_validate(j) for j in jobs], today=TODAY) == 1.0


@pytest.mark.parametrize(("years_wanted", "score"), [(5, 1.0), (10, 0.69), (None, None), (0, None)])
def test_experience_score(years_wanted: int | None, score: float | None) -> None:
    req = posting(years_of_experience={"min": years_wanted, "max": None})

    scores = score_match(req, candidate(), today=TODAY)  # 2020-01 to now = 6.9 years

    assert scores.candidate_years == 6.9
    assert dim(scores, Dimension.EXPERIENCE).score == score


def test_more_years_than_the_maximum_is_not_penalized() -> None:
    req = posting(years_of_experience={"min": 2, "max": 4})

    assert dim(score_match(req, candidate(), today=TODAY), Dimension.EXPERIENCE).score == 1.0


# --- languages (F4: optional languages) ----------------------------------------------------


def test_missing_optional_language_is_not_a_gap() -> None:
    scores = score_match(posting(), candidate(), today=TODAY)  # no Dutch, which is optional

    assert scores.matched_languages == ["English"]
    assert scores.missing_languages == []
    assert dim(scores, Dimension.LANGUAGES).score == 1.0


def test_missing_required_language_is_a_gap() -> None:
    req = posting(languages=[{"language": "German", "level": "C1", "required": True}])

    scores = score_match(req, candidate(), today=TODAY)

    assert scores.missing_languages == ["German"]
    assert dim(scores, Dimension.LANGUAGES).score == 0.0


def test_only_optional_languages_means_the_dimension_does_not_apply() -> None:
    req = posting(languages=[{"language": "Dutch", "level": None, "required": False}])

    assert dim(score_match(req, candidate(), today=TODAY), Dimension.LANGUAGES).score is None


# --- work mode, location, seniority --------------------------------------------------------


@pytest.mark.parametrize(("mode", "score"), [("hybrid", 1.0), ("remote", 1.0), ("onsite", 0.0)])
def test_work_mode(mode: str, score: float) -> None:
    scores = score_match(posting(work_mode=mode), candidate(), today=TODAY)

    assert dim(scores, Dimension.WORK_MODE).score == score


def test_location_matches_by_text_and_is_skipped_for_remote_roles() -> None:
    assert dim(score_match(posting(), candidate(), today=TODAY), Dimension.LOCATION).score == 1.0
    berlin = posting(location="Berlin, Germany")
    assert dim(score_match(berlin, candidate(), today=TODAY), Dimension.LOCATION).score == 0.0
    remote = posting(work_mode="remote", location="Berlin, Germany")
    assert dim(score_match(remote, candidate(), today=TODAY), Dimension.LOCATION).score is None


@pytest.mark.parametrize(
    ("locations", "score"),
    [
        (["Europe"], None),  # F12: a region alone is not compared
        (["EU", "worldwide"], None),
        (["Europe", "Amsterdam"], 1.0),  # a matching specific place still counts
        (["Europe", "Lisbon"], None),  # no specific match, but the region might cover it
        (["Lisbon"], 0.0),  # only specific places, none matching
    ],
    ids=["region", "regions", "region-and-match", "region-and-other-city", "other-city"],
)
def test_broad_regions_are_not_scored_against_a_place(
    locations: list[str], score: float | None
) -> None:
    prefs = {"work_modes": ["hybrid"], "locations": locations, "titles": [], "seniority": []}

    scores = score_match(posting(), candidate(preferences=prefs), today=TODAY)

    assert dim(scores, Dimension.LOCATION).score == score


def test_a_region_only_candidate_is_not_penalized_in_the_overall_score() -> None:
    # The first live match: "Europe" vs Amsterdam scored 0 and cost 5 points.
    europe = {
        "work_modes": ["hybrid"],
        "locations": ["Europe"],
        "titles": [],
        "seniority": ["senior"],
    }
    amsterdam = {**europe, "locations": ["Amsterdam"]}

    with_region = score_match(
        posting(nice_to_have_skills=[]), candidate(preferences=europe), today=TODAY
    )
    with_city = score_match(
        posting(nice_to_have_skills=[]), candidate(preferences=amsterdam), today=TODAY
    )

    assert with_region.overall == with_city.overall == 100
    assert "names a region (Europe)" in dim(with_region, Dimension.LOCATION).detail


@pytest.mark.parametrize(
    ("level", "score"), [("senior", 1.0), ("mid", 0.5), ("lead", 0.5), ("junior", 0.0)]
)
def test_seniority_one_level_off_is_half(level: str, score: float) -> None:
    scores = score_match(posting(seniority=level), candidate(), today=TODAY)

    assert dim(scores, Dimension.SENIORITY).score == score


def test_preferences_not_stated_mean_dimensions_do_not_apply() -> None:
    no_preferences = candidate(
        preferences={"work_modes": [], "locations": [], "titles": [], "seniority": []}
    )

    scores = score_match(posting(), no_preferences, today=TODAY)

    for d in (Dimension.WORK_MODE, Dimension.LOCATION, Dimension.SENIORITY):
        assert dim(scores, d).score is None


# --- overall -------------------------------------------------------------------------------


def test_a_perfect_match_is_100() -> None:
    assert score_match(posting(nice_to_have_skills=[]), candidate(), today=TODAY).overall == 100


def test_overall_reweights_over_the_dimensions_that_apply() -> None:
    # Only required skills (1 of 2) and work mode (0) apply: (0.4 * 0.5 + 0.1 * 0) / 0.5 = 40.
    req = posting(
        required_skills=["Python", "Go"],
        nice_to_have_skills=[],
        years_of_experience={"min": None, "max": None},
        languages=[],
        work_mode="onsite",
        location=None,
        seniority=None,
    )

    scores = score_match(req, candidate(), today=TODAY)

    assert scores.overall == 40


def test_nothing_to_compare_is_zero_not_an_error() -> None:
    req = posting(
        required_skills=[], nice_to_have_skills=[], years_of_experience={"min": None, "max": None},
        languages=[], work_mode=None, location=None, seniority=None,
    )  # fmt: skip

    assert score_match(req, candidate(), today=TODAY).overall == 0


def test_weights_sum_to_one() -> None:
    assert sum(WEIGHTS.values()) == pytest.approx(1.0)
    assert set(WEIGHTS) == set(Dimension)
