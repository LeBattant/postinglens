"""The eval's comparison rules (eval/metrics.py). A wrong rule here would misreport every run."""

from typing import Any

import pytest

from app.services.requirements import PostingRequirements
from eval.metrics import (
    FAILED,
    ListScore,
    accuracy,
    degree_levels,
    micro_prf,
    score_case,
    spread,
)


def req(**overrides: Any) -> PostingRequirements:
    data: dict[str, Any] = {
        "title": "Backend Engineer",
        "company": "Fernwood Health",
        "location": "Berlin, Germany",
        "work_mode": "hybrid",
        "seniority": None,
        "required_skills": ["Python", "PostgreSQL"],
        "nice_to_have_skills": ["Kubernetes"],
        "years_of_experience": {"min": 3, "max": None},
        "education": None,
        "languages": [{"language": "English", "level": "fluent", "required": True}],
        "deadline": "2027-01-31",
    }
    data.update(overrides)
    return PostingRequirements.model_validate(data)


def test_a_correct_extraction_is_correct_on_every_field() -> None:
    score = score_case(req(), req())

    assert all(s.correct for s in score.scalars.values())
    assert all(s.correct for s in score.lists.values())
    assert score.wrong_fields == []


def test_single_values_ignore_case_and_spacing_but_nothing_else() -> None:
    assert score_case(req(), req(title="backend  engineer")).scalars["title"].correct
    # F2: work-mode details in the location are an error, which is what the eval must measure.
    location = score_case(req(), req(location="Berlin, Germany (hybrid)")).scalars["location"]
    assert not location.correct
    assert (location.expected, location.got) == ("Berlin, Germany", "Berlin, Germany (hybrid)")


@pytest.mark.parametrize(
    ("expected", "got", "correct"),
    [
        (None, None, True),
        (None, "senior", False),  # invented
        ("senior", None, False),  # missed
    ],
)
def test_null_only_matches_null(expected: str | None, got: str | None, correct: bool) -> None:
    assert score_case(req(seniority=expected), req(seniority=got)).scalars["seniority"].correct is (
        correct
    )


@pytest.mark.parametrize(
    ("years", "shown"),
    [
        ({"min": 3, "max": None}, "3+"),
        ({"min": 2, "max": 4}, "2-4"),
        ({"min": None, "max": 2}, "?-2"),
        ({"min": None, "max": None}, "null"),
    ],
)
def test_years_are_shown_readably(years: dict[str, int | None], shown: str) -> None:
    assert score_case(req(), req(years_of_experience=years)).scalars["years_of_experience"].got == (
        shown
    )


def test_up_to_two_years_is_not_zero_to_two() -> None:
    # The labelling guide writes "first experience (0-2 years)" as min 0: min null is a miss.
    gold = req(years_of_experience={"min": 0, "max": 2})

    got = req(years_of_experience={"min": None, "max": 2})

    assert not score_case(gold, got).scalars["years_of_experience"].correct


@pytest.mark.parametrize(
    ("expected", "got", "correct"),
    [
        (None, None, True),
        ("Bachelor's degree in computer science", None, False),
        (None, "Bachelor's degree", False),
        ("Bachelor's or Master's degree in a quantitative field", "BSc or MSc", True),
        ("MSc or PhD in computer science", "Master's or doctorate in CS or statistics", True),
        ("MSc or PhD in computer science", "PhD in computer science", False),
        ("Degree in computer science or comparable vocational training", "A CS degree", True),
        ("Degree in computer science", "Bachelor's degree in computer science", False),
    ],
)
def test_education_is_compared_by_degree_level(
    expected: str | None, got: str | None, correct: bool
) -> None:
    assert score_case(req(education=expected), req(education=got)).scalars["education"].correct is (
        correct
    )


def test_degree_levels() -> None:
    assert degree_levels("B.Sc. or M.Sc.") == {"bachelor", "master"}
    assert degree_levels("BA in design, MBA welcome") == {"bachelor", "master"}
    assert degree_levels("Ph.D. in physics") == {"phd"}
    assert degree_levels("A degree in engineering") == frozenset()


def test_skill_lists_report_what_is_missing_and_what_is_extra() -> None:
    got = req(required_skills=["python", "query tuning"])  # case does not matter

    skills = score_case(req(), got).lists["required_skills"]

    assert (skills.matched, skills.missing, skills.extra) == (1, ("PostgreSQL",), ("query tuning",))


def test_all_skills_shows_skills_found_but_put_in_the_wrong_list() -> None:
    # F3: "FastAPI or Django" belongs in nice-to-have; a model that puts it in required found the
    # skills but filed them wrongly. all_skills separates the two kinds of mistake.
    gold = req(required_skills=["Python"], nice_to_have_skills=["FastAPI", "Django"])
    got = req(required_skills=["Python", "FastAPI", "Django"], nice_to_have_skills=[])

    score = score_case(gold, got)

    assert score.lists["required_skills"].extra == ("FastAPI", "Django")
    assert score.lists["nice_to_have_skills"].missing == ("FastAPI", "Django")
    assert score.lists["all_skills"].correct
    assert "all_skills" not in score.wrong_fields  # never listed as an error of its own


def test_a_language_needs_the_same_level_and_required_flag() -> None:
    gold = req(
        languages=[
            {"language": "English", "level": "C1", "required": True},
            {"language": "Dutch", "level": None, "required": False},
        ]
    )
    got = req(
        languages=[
            {"language": "english", "level": "c1", "required": True},
            {"language": "Dutch", "level": None, "required": True},  # F4: optional read as required
        ]
    )

    languages = score_case(gold, got).lists["languages"]

    assert languages.matched == 1
    assert languages.missing == ("Dutch (optional)",)
    assert languages.extra == ("Dutch (required)",)


def test_a_failed_extraction_is_wrong_on_every_field() -> None:
    score = score_case(req(seniority=None), None)

    assert not any(s.correct for s in score.scalars.values())  # even where the gold is null
    assert score.scalars["title"].got == FAILED
    assert score.lists["required_skills"].missing == ("Python", "PostgreSQL")
    assert score.lists["required_skills"].extra == ()


def test_lists_are_micro_averaged() -> None:
    # 1 of 1 right in one case, 1 of 3 in the other: 2 of 4 overall, not the mean of 1.0 and 0.33.
    scores = [
        ListScore(missing=(), extra=(), matched=1),
        ListScore(missing=("A", "B"), extra=("C",), matched=1),
    ]

    prf = micro_prf(scores)

    assert prf.precision == pytest.approx(2 / 3)
    assert prf.recall == pytest.approx(2 / 4)
    assert prf.f1 == pytest.approx(2 * (2 / 3) * (2 / 4) / (2 / 3 + 2 / 4))


def test_nothing_expected_and_nothing_found_is_perfect() -> None:
    assert micro_prf([ListScore(missing=(), extra=(), matched=0)]).f1 == 1.0


def test_something_found_where_nothing_was_expected_scores_zero() -> None:
    prf = micro_prf([ListScore(missing=(), extra=("Python",), matched=0)])

    assert (prf.precision, prf.recall, prf.f1) == (0.0, 1.0, 0.0)


def test_nothing_expected_but_everything_missed_scores_zero() -> None:
    assert micro_prf([ListScore(missing=("Python",), extra=(), matched=0)]).f1 == 0.0


def test_accuracy_and_spread() -> None:
    gold = req()
    scores = [score_case(gold, req()).scalars["title"], score_case(gold, None).scalars["title"]]

    assert accuracy(scores) == 0.5
    result = spread([0.5, 1.0, 0.75])
    assert (result.mean, result.low, result.high) == (0.75, 0.5, 1.0)
