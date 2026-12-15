"""The gold dataset and the held-out set: postings with their correct requirements, checked by a
person (eval/LABELLING.md)."""

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.requirements import PostingRequirements

GOLD_DIR = Path(__file__).resolve().parent / "gold"
# Never used to write a prompt, only to measure one (eval/LABELLING.md, "The held-out set").
HOLDOUT_DIR = Path(__file__).resolve().parent / "holdout"
FIRST_HOLDOUT_ID = "101"

# Kinds of case, so the eval can report scores per kind. Findings refer to the roadmap's log.
Tag = Literal[
    "baseline",
    "remote",
    "hybrid",
    "onsite",
    "x-or-y",  # F3: "A or B" skills
    "optional-language",  # F4
    "granularity",  # F5: platform and services
    "qualifiers",  # F6 / F11: sub-skills and generic concepts that are not skills
    "location-format",  # F2: work-mode details next to the place
    "injection",  # F7: prompt injection with real requirements after it
    "non-english",
    "sparse",  # little information: nothing may be invented
    "boilerplate",  # requirements buried in long text
    "prose",  # requirements in sentences, not lists
    "deadline",
    "education",
    "seniority-word",  # seniority from a non-obvious word ("Medior")
    "both-lists",  # rule 9: a skill named as required and as a plus is required
    "agency",  # an agency recruiting for an unnamed client: company is null
]


class GoldCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[0-9]{3}$")
    name: str = Field(min_length=1, max_length=100)
    tags: list[Tag] = Field(min_length=1)
    checks: list[str] = Field(min_length=1, description="What a reviewer should look at first.")
    reviewed: bool  # set by a person after checking every label
    text: str = Field(min_length=1)
    expected: PostingRequirements

    @property
    def held_out(self) -> bool:
        return self.id >= FIRST_HOLDOUT_ID


def load_gold(directory: Path = GOLD_DIR) -> list[GoldCase]:
    return [
        GoldCase.model_validate_json(path.read_text(encoding="utf-8"))
        for path in sorted(directory.glob("[0-9][0-9][0-9].json"))
    ]
