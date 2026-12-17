"""The verdict and the order of the gaps, decided in code (app/services/match_facts.py)."""

import pytest

from app.services.match_facts import MatchFacts, match_facts, verdict
from app.services.matching import MatchScores, SkillMatch, score_match
from app.services.requirements import PostingRequirements
from eval.explanation_checks import FIELD_NAMES, check
from eval.judge_set import TODAY, load_profiles, postings

BASE = score_match(postings()["001"], load_profiles()["backend_python"], today=TODAY)


def scores(overall: int, *, matched: int = 3, missing: int = 0) -> MatchScores:
    return BASE.model_copy(
        update={
            "overall": overall,
            "matched_required": [SkillMatch(skill=f"M{n}", via=None) for n in range(matched)],
            "missing_required": [f"X{n}" for n in range(missing)],
        }
    )


def facts(title: str | None, missing: list[str], **update: object) -> MatchFacts:
    requirements: PostingRequirements = postings()["001"].model_copy(update={"title": title})
    return match_facts(
        requirements, BASE.model_copy(update={"missing_required": missing, **update})
    )


@pytest.mark.parametrize(
    ("s", "expected"),
    [
        (scores(49), "a limited fit"),
        (scores(50), "a moderate fit"),
        (scores(64), "a moderate fit"),
        (scores(65), "a good fit"),
        (scores(67, matched=2, missing=4), "a moderate fit"),  # most required skills missing
        (scores(67, matched=5, missing=5), "a good fit"),
        (scores(79), "a good fit"),
        (scores(85, missing=1), "a good fit"),
        (scores(80), "a strong fit"),
        (scores(100), "a strong fit"),
    ],
)
def test_the_verdict(s: MatchScores, expected: str) -> None:
    assert verdict(s) == expected


def test_the_verdict_always_passes_the_judges_rule() -> None:
    for overall in range(101):
        for missing in range(5):
            s = scores(overall, missing=missing)
            assert check(f"You are {verdict(s)} for this role ({overall}).", s) == []


def test_no_verdict_when_nothing_was_compared() -> None:
    empty = [d.model_copy(update={"score": None}) for d in BASE.dimensions]

    assert verdict(BASE.model_copy(update={"overall": 0, "dimensions": empty})) is None


def test_a_skill_in_the_title_comes_first() -> None:
    found = facts("Senior .NET Developer", ["C#", ".NET", "Azure", "Azure Functions"])

    assert [(g.name, g.reason) for g in found.gaps] == [
        (".NET", "the job title names it"),
        ("Azure", "Azure Functions belongs to it"),
        ("C#", None),
    ]
    assert found.others == 0  # Azure Functions is named in Azure's reason


@pytest.mark.parametrize(
    ("title", "skill", "named"),
    [
        ("Senior Mobile Engineer (React Native)", "React Native", True),
        ("Senior Machine Learning Engineer", "Machine learning", True),
        ("C++ Developer", "C++", True),
        ("JavaScript Developer", "Java", False),
        ("C# Developer", "C", False),
        ("ASP.NET Developer", ".NET", False),
        ("Principal Engineer, Search", "Elasticsearch", False),
        (None, "Python", False),
    ],
)
def test_the_title_has_to_name_the_skill_itself(title: str | None, skill: str, named: bool) -> None:
    [gap] = facts(title, [skill]).gaps

    assert (gap.reason is not None) is named


def test_a_platform_comes_first_and_its_services_are_not_named_twice() -> None:
    services = ["Google Cloud Run", "BigQuery", "Google Cloud Pub/Sub"]
    found = facts("Data Engineer", [*services, "Google Cloud", "dbt", "Airflow", "Kafka"])

    assert found.gaps[0].name == "Google Cloud"
    assert found.gaps[0].reason == "Google Cloud Run and BigQuery belong to it"
    assert [g.name for g in found.gaps[1:]] == ["dbt", "Airflow"]
    assert found.others == 2  # Kafka, and Pub/Sub after it


def test_a_platform_in_the_title_gives_the_title_as_the_reason() -> None:
    found = facts("Azure Engineer", ["Azure Functions", "Azure"])

    assert [(g.name, g.reason) for g in found.gaps] == [
        ("Azure", "the job title names it"),
        ("Azure Functions", None),
    ]


def test_languages_are_always_named_and_optional_skills_only_alone() -> None:
    required = facts("Role", ["A", "B", "C", "D"], missing_languages=["Dutch"])
    optional = facts("Role", [], missing_nice_to_have=["E", "F"])

    assert [(g.name, g.kind) for g in required.gaps][-1] == ("Dutch", "required language")
    assert (len(required.gaps), required.others) == (4, 1)
    assert [(g.name, g.kind) for g in optional.gaps] == [
        ("E", "optional skill"),
        ("F", "optional skill"),
    ]


def test_only_compared_dimensions_below_full_score_are_mismatches() -> None:
    frontend = load_profiles()["frontend_junior"]
    lead = postings()["022"]

    found = match_facts(lead, score_match(lead, frontend, today=TODAY)).mismatches

    # London was not compared with "Europe" (F12), and hybrid fits.
    assert [(m.about, m.detail) for m in found] == [
        ("years of experience", "2.2 of 7+ years."),
        ("level", "lead."),
    ]


def test_its_field_names_could_not_be_taken_for_internal_terms() -> None:
    names = set(facts("Role", ["A"]).model_dump())

    assert not names & FIELD_NAMES and not any("_" in name for name in names)
