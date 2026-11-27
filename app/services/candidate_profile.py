"""The structured candidate profile: what a posting is matched against (step 2.2).

Like PostingRequirements, this model is the JSON schema for the model's answer (when a profile is
structured from text), its validation, and the shape stored in Profile.data. Its top-level fields
are the sections get_profile_section can read (app/services/profiles.PROFILE_SECTIONS).
"""

from typing import Self

from pydantic import Field, model_validator

from app.llm.schema import StrictModel
from app.services.requirements import Seniority, WorkMode

YEAR_MONTH = r"^[0-9]{4}-(0[1-9]|1[0-2])$"


class WorkExperience(StrictModel):
    title: str = Field(min_length=1, max_length=200)
    company: str | None = Field(max_length=200)
    start: str | None = Field(pattern=YEAR_MONTH, description="YYYY-MM, or null if unknown.")
    end: str | None = Field(
        pattern=YEAR_MONTH, description="YYYY-MM, or null for the current job or if unknown."
    )
    skills: list[str] = Field(max_length=30, description="Technical skills used in this job.")
    summary: str | None = Field(max_length=1000, description="What the candidate did, briefly.")

    @model_validator(mode="after")
    def _end_not_before_start(self) -> Self:
        # "YYYY-MM" strings sort like dates, so a string comparison is enough.
        if self.start and self.end and self.end < self.start:
            raise ValueError(f"end ({self.end}) is before start ({self.start})")
        return self


class EducationEntry(StrictModel):
    degree: str = Field(min_length=1, max_length=200, description='e.g. "BSc", "MSc", "PhD".')
    field_of_study: str | None = Field(max_length=200)
    institution: str | None = Field(max_length=200)
    year: int | None = Field(ge=1950, le=2100, description="Year of completion, or null.")


class LanguageSkill(StrictModel):
    language: str = Field(min_length=1, max_length=50)
    level: str | None = Field(max_length=30, description='e.g. "native", "C1", "fluent".')


class Preferences(StrictModel):
    work_modes: list[WorkMode] = Field(max_length=3)
    locations: list[str] = Field(max_length=20, description="Places the candidate would work.")
    titles: list[str] = Field(max_length=20, description="Job titles the candidate is looking for.")
    seniority: list[Seniority] = Field(max_length=6)


class CandidateProfile(StrictModel):
    summary: str | None = Field(max_length=2000, description="Short professional summary.")
    skills: list[str] = Field(max_length=100, description="All technical skills.")
    experience: list[WorkExperience] = Field(max_length=30, description="Newest first.")
    education: list[EducationEntry] = Field(max_length=10)
    languages: list[LanguageSkill] = Field(max_length=15)
    preferences: Preferences
