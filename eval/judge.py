"""LLM-as-judge for match explanations (step 2.6, ADR-019).

The judge reads what the explainer could read (the posting's requirements, the computed scores and
the candidate profile) plus the explanation, and grades faithfulness and usefulness from 1 to 5
with the rubrics in prompts/judge_v1.md. It runs on a different, larger model than the explainer:
a model grading its own kind of output tends to share its blind spots.
"""

import enum
import json
from dataclasses import dataclass

from pydantic import Field

from app.db.models import LLMCallPurpose
from app.llm.prompts import load_prompt, wrap_untrusted
from app.llm.schema import StrictModel
from app.llm.structured import output_schema, run_structured
from app.llm.tools import ToolContext, ToolRegistry
from app.llm.types import CallMeta, Message, Usage
from app.services.candidate_profile import CandidateProfile
from app.services.matching import MatchScores
from app.services.requirements import PostingRequirements

# judge_v2 replaced v1 on 2026-11-30: usefulness no longer constant, agreement with the
# second model up (ADR-020, eval/reports/*_calibration_*_judge_v2_*).
DEFAULT_JUDGE_PROMPT = "judge_v2"
INVALID_DETAIL = "The judge did not return a valid verdict."


class Problem(enum.StrEnum):
    UNSUPPORTED_CLAIM = "unsupported_claim"
    WRONG_STATUS = "wrong_status"
    VERDICT_MISMATCH = "verdict_mismatch"
    SCORING_GAP_AS_FACT = "scoring_gap_as_fact"  # F13: the F12 artifact stated as a fact
    INTERNAL_TERMS = "internal_terms"  # F13: "years_of_experience"
    NO_PRIORITIES = "no_priorities"  # F13: every skill listed
    TOO_LONG = "too_long"


class Grade(StrictModel):
    # Reasons before the score: the grade should follow from what was found, not the other way.
    reasons: str = Field(min_length=1, max_length=800, description="1 to 3 short sentences.")
    score: int = Field(ge=1, le=5)


class JudgeVerdict(StrictModel):
    faithfulness: Grade
    usefulness: Grade
    problems: list[Problem] = Field(max_length=7, description="Empty when there are none.")


OUTPUT = output_schema("judge_verdict", JudgeVerdict)


@dataclass(frozen=True, slots=True)
class JudgeResult:
    verdict: JudgeVerdict
    model: str
    prompt_version: str
    usage: Usage


def judge_message(
    requirements: PostingRequirements,
    scores: MatchScores,
    profile: CandidateProfile,
    explanation: str,
) -> str:
    data = json.dumps(
        {
            "posting": requirements.model_dump(mode="json"),
            "match": scores.model_dump(mode="json"),
            "profile": profile.model_dump(mode="json"),
        },
        ensure_ascii=False,
    )
    # Both blocks are untrusted: the explanation is model output built from posting text.
    return "\n\n".join(
        [
            wrap_untrusted("match", data, "Grade the explanation below against this match data."),
            wrap_untrusted("explanation", explanation, "The explanation to grade:"),
        ]
    )


def judge_explanation(
    context: ToolContext,
    requirements: PostingRequirements,
    scores: MatchScores,
    profile: CandidateProfile,
    explanation: str,
    *,
    prompt_version: str = DEFAULT_JUDGE_PROMPT,
) -> JudgeResult:
    prompt = load_prompt(prompt_version)
    result = run_structured(
        context,
        JudgeVerdict,
        [
            Message.system(prompt.text),
            Message.user(judge_message(requirements, scores, profile, explanation)),
        ],
        meta=CallMeta(LLMCallPurpose.JUDGE, prompt.version, context.user.id),
        output=OUTPUT,
        tools=ToolRegistry(),  # everything is in the message
        max_tool_rounds=0,
        invalid_detail=INVALID_DETAIL,
    )
    # Duplicates would count one problem twice in the report.
    verdict = result.value.model_copy(
        update={"problems": list(dict.fromkeys(result.value.problems))}
    )
    return JudgeResult(verdict, result.model, prompt.version, result.usage)
