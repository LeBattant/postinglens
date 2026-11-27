import json
from datetime import date
from typing import Any

import pytest
from pydantic import ValidationError

from app.services.extraction import OUTPUT
from app.services.requirements import PostingRequirements, Seniority, WorkMode


def valid(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "title": "Senior Backend Engineer",
        "company": "Acme",
        "location": "Berlin, Germany",
        "work_mode": "hybrid",
        "seniority": "senior",
        "required_skills": ["Python", "PostgreSQL"],
        "nice_to_have_skills": ["Kubernetes"],
        "years_of_experience": {"min": 5, "max": None},
        "education": None,
        "languages": [{"language": "English", "level": "C1"}],
        "deadline": "2026-12-31",
    }
    data.update(overrides)
    return data


def test_a_valid_answer_parses() -> None:
    req = PostingRequirements.model_validate_json(json.dumps(valid()))

    assert req.work_mode is WorkMode.HYBRID
    assert req.seniority is Seniority.SENIOR
    assert req.deadline == date(2026, 12, 31)
    assert req.years_of_experience.min == 5


def test_everything_can_be_unknown() -> None:
    empty = valid(
        title=None, company=None, location=None, work_mode=None, seniority=None,
        required_skills=[], nice_to_have_skills=[], years_of_experience={"min": None, "max": None},
        education=None, languages=[], deadline=None,
    )  # fmt: skip

    assert PostingRequirements.model_validate(empty).title is None


@pytest.mark.parametrize(
    ("overrides", "error"),
    [
        ({"years_of_experience": {"min": 5, "max": 2}}, "min (5) is greater than max (2)"),
        ({"work_mode": "on-site"}, "work_mode"),
        ({"seniority": "rockstar"}, "seniority"),
        ({"deadline": "next Friday"}, "deadline"),
        ({"salary": "100k"}, "Extra inputs are not permitted"),  # e.g. a prompt-injected field
        ({"required_skills": ["x"] * 51}, "required_skills"),
    ],
    ids=["min-above-max", "work-mode", "seniority", "deadline", "extra-field", "too-many-skills"],
)
def test_invalid_answers_are_rejected(overrides: dict[str, Any], error: str) -> None:
    with pytest.raises(ValidationError, match=error.replace("(", r"\(").replace(")", r"\)")):
        PostingRequirements.model_validate(valid(**overrides))


def test_missing_fields_are_rejected() -> None:
    data = valid()
    del data["deadline"]

    with pytest.raises(ValidationError, match="deadline"):
        PostingRequirements.model_validate(data)


def test_output_schema_requires_every_field() -> None:
    schema = OUTPUT.schema

    assert OUTPUT.name == "posting_requirements"
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == set(PostingRequirements.model_fields)
