"""Structure the sample CVs in scripts/samples/profiles/ with the real model and show the result.

    make profile-demo

Needs OPENAI_API_KEY and the database (make up migrate seed). Costs well under a cent per CV.
Nothing is stored except the llm_calls rows (under the "extract-demo" user).

Also checks live that OpenAI accepts the profile schema (it uses a regex pattern for dates), and
the sample CV includes a prompt-injection line to see whether the model ignores it.
"""

import json
import sys
import time
from pathlib import Path

from sqlalchemy import select

from app.core.logging import configure_logging
from app.db.models import LLMCallPurpose, User
from app.db.session import get_sessionmaker
from app.llm.client import get_llm_client
from app.llm.errors import LLMError
from app.llm.pricing import estimate_cost
from app.llm.prompts import load_prompt, wrap_cv
from app.llm.structured import run_structured
from app.llm.tools import ToolContext, ToolRegistry
from app.llm.types import CallMeta, Message
from app.services.candidate_profile import CandidateProfile
from app.services.profiles import DEFAULT_PROMPT, INVALID_DETAIL, OUTPUT, normalize_profile
from scripts._checks import require_database

SAMPLES = Path(__file__).parent / "samples" / "profiles"
DEMO_USER = "extract-demo"


def main() -> None:
    configure_logging("WARNING")
    require_database()  # before any API call
    try:
        llm = get_llm_client()
    except LLMError:
        sys.exit("OPENAI_API_KEY is not set. Add it to .env (see .env.example) and run again.")
    prompt = load_prompt(DEFAULT_PROMPT)

    with get_sessionmaker()() as db:
        user = db.scalar(select(User).where(User.name == DEMO_USER))
        if user is None:
            user = User(name=DEMO_USER)
            db.add(user)
            db.commit()

        for path in sorted(SAMPLES.glob("*.txt")):
            print(f"=== {path.name}")
            start = time.perf_counter()
            try:
                result = run_structured(
                    ToolContext(db=db, user=user, llm=llm),
                    CandidateProfile,
                    [
                        Message.system(prompt.text),
                        Message.user(wrap_cv(path.read_text(encoding="utf-8"))),
                    ],
                    meta=CallMeta(LLMCallPurpose.PROFILE, prompt.version, user.id),
                    output=OUTPUT,
                    tools=ToolRegistry(),
                    max_tool_rounds=0,
                    invalid_detail=INVALID_DETAIL,
                )
            except LLMError as exc:
                print(f"  FAILED: {exc.detail}\n")
                continue
            profile = normalize_profile(db, result.value)
            print(json.dumps(profile.model_dump(mode="json"), indent=2))
            seconds = time.perf_counter() - start
            cost = estimate_cost(result.model, result.usage)
            print(
                f"  {seconds:.1f} s, repaired: {result.repaired}, about ${cost} ({result.model})\n"
            )
        db.rollback()


if __name__ == "__main__":
    main()
