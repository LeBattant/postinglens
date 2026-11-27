"""The structured requirements extracted from a posting.

This model is three things at once: the JSON schema the model must answer in (structured
outputs), the validation of that answer, and the `data` stored on an extraction row. Changing it
changes all three, so a change also needs a new prompt version and a re-run of the eval.
"""

import enum
from datetime import date
from typing import Self

from pydantic import Field, model_validator

from app.llm.schema import StrictModel


class WorkMode(enum.StrEnum):
    REMOTE = "remote"
    HYBRID = "hybrid"
    ONSITE = "onsite"


class Seniority(enum.StrEnum):
    INTERN = "intern"
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    LEAD = "lead"
    PRINCIPAL = "principal"


class YearsOfExperience(StrictModel):
    min: int | None = Field(ge=0, le=50, description="Minimum years, or null.")
    max: int | None = Field(ge=0, le=50, description="Maximum years, or null.")

    @model_validator(mode="after")
    def _min_not_above_max(self) -> Self:
        # A schema cannot express this rule, so a violation goes back to the model as a repair.
        if self.min is not None and self.max is not None and self.min > self.max:
            raise ValueError(f"min ({self.min}) is greater than max ({self.max})")
        return self


class LanguageRequirement(StrictModel):
    language: str = Field(min_length=1, max_length=50, description='e.g. "German".')
    level: str | None = Field(max_length=30, description='As stated, e.g. "C1", "fluent".')
    # F4 (roadmap): "Dutch is a plus" must not count like "fluent English required". No default:
    # strict schemas need every field required, so stored rows got it from a data migration.
    required: bool = Field(description="false when described as a plus, preferred or optional.")


class PostingRequirements(StrictModel):
    title: str | None = Field(max_length=200)
    company: str | None = Field(max_length=200)
    location: str | None = Field(max_length=200)
    work_mode: WorkMode | None
    seniority: Seniority | None
    required_skills: list[str] = Field(max_length=50)
    nice_to_have_skills: list[str] = Field(max_length=50)
    years_of_experience: YearsOfExperience
    education: str | None = Field(max_length=300)
    languages: list[LanguageRequirement] = Field(max_length=10)
    deadline: date | None = Field(description="YYYY-MM-DD, or null.")
