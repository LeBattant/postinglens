"""Run a real extraction on the sample postings in scripts/samples/ and show the result.

    make extract-demo

Needs OPENAI_API_KEY and the database (make up migrate). Costs about a cent for both samples.
Nothing is stored except the llm_calls rows, under a user named "extract-demo".

One sample tries a prompt injection: the result shows whether the model kept to the posting.
"""

import json
import sys
import time
from pathlib import Path

from sqlalchemy import select

from app.core.logging import configure_logging
from app.db.models import User
from app.db.session import get_sessionmaker
from app.llm.client import get_llm_client
from app.llm.errors import LLMError
from app.llm.pricing import estimate_cost
from app.llm.tools import ToolContext
from app.services.extraction import extract_requirements
from scripts._checks import require_database

SAMPLES = Path(__file__).parent / "samples"
DEMO_USER = "extract-demo"


def main() -> None:
    configure_logging("WARNING")
    require_database()  # before any API call
    try:
        llm = get_llm_client()
    except LLMError:
        sys.exit("OPENAI_API_KEY is not set. Add it to .env (see .env.example) and run again.")

    with get_sessionmaker()() as db:
        user = db.scalar(select(User).where(User.name == DEMO_USER))
        if user is None:
            user = User(name=DEMO_USER)
            db.add(user)
            db.commit()  # committed: llm_calls rows reference this user

        for path in sorted(SAMPLES.glob("*.txt")):
            print(f"=== {path.name}")
            start = time.perf_counter()
            try:
                result = extract_requirements(
                    ToolContext(db=db, user=user, llm=llm), path.read_text(encoding="utf-8")
                )
            except LLMError as exc:
                print(f"  FAILED: {exc.detail}\n")
                continue
            seconds = time.perf_counter() - start
            print(json.dumps(result.requirements.model_dump(mode="json"), indent=2))
            print(
                f"  {seconds:.1f} s, {result.model_calls} model calls, {result.tool_calls} tool "
                f"calls, repaired: {result.repaired}"
            )
            usage = result.usage
            print(
                f"  {usage.input_tokens} input / {usage.output_tokens} output tokens, "
                f"about ${estimate_cost(result.model, usage)} ({result.model})\n"
            )
        db.rollback()  # tools only read; nothing else to keep


if __name__ == "__main__":
    main()
