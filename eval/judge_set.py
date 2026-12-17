"""The judge set (step 2.6): fixed pairs of a gold posting and a synthetic candidate profile.

The posting side is the gold labels, not an extraction: the judge grades explanations, and
extraction errors would make a good explanation of wrong data look unfaithful.

Two sets: `pairs.json`, whose explanations are read to write a prompt, and `holdout_pairs.json`
(ids from J21), which only measures one. Its reports leave the explanations out
(eval/LABELLING.md).
"""

from datetime import date
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from app.services.candidate_profile import CandidateProfile
from app.services.requirements import PostingRequirements
from eval.gold import load_gold

JUDGE_DIR = Path(__file__).resolve().parent / "judge_data"
PAIRS_FILE = JUDGE_DIR / "pairs.json"
HOLDOUT_PAIRS_FILE = JUDGE_DIR / "holdout_pairs.json"
FIRST_HOLDOUT_PAIR = "J21"
# Fixed, so years of experience (and so the scores) do not change from one run to the next.
TODAY = date(2026, 11, 30)


class JudgePair(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^J[0-9]{2}$")
    posting: str = Field(pattern=r"^[0-9]{3}$", description="A gold case id.")
    profile: str = Field(pattern=r"^[a-z_]+$", description="A file in judge_data/profiles.")
    note: str = Field(min_length=1, max_length=200, description="What this pair is for.")

    @property
    def held_out(self) -> bool:
        return self.id >= FIRST_HOLDOUT_PAIR


def load_profiles(directory: Path = JUDGE_DIR / "profiles") -> dict[str, CandidateProfile]:
    return {
        path.stem: CandidateProfile.model_validate_json(path.read_text(encoding="utf-8"))
        for path in sorted(directory.glob("*.json"))
    }


def load_pairs(path: Path = PAIRS_FILE) -> list[JudgePair]:
    return TypeAdapter(list[JudgePair]).validate_json(path.read_text(encoding="utf-8"))


def postings() -> dict[str, PostingRequirements]:
    return {case.id: case.expected for case in load_gold()}
