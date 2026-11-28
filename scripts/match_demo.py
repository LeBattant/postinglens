"""The whole flow, live: extract the sample posting, structure the sample CV, match and explain.

    make match-demo

Needs OPENAI_API_KEY and the database (make up migrate seed). About 3 LLM calls plus embeddings,
under a cent in total. The posting, profile, extraction and match it creates are deleted at the
end; the llm_calls rows stay (under the "extract-demo" user), so the cost is on record.
"""

import sys
import textwrap
import time
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select

from app.core.logging import configure_logging
from app.db.models import LLMCall, User
from app.db.session import get_sessionmaker
from app.llm.client import get_llm_client
from app.llm.errors import LLMError
from app.services.extraction import run_extraction
from app.services.matches import create_match, match_scores
from app.services.postings import create_text_posting
from app.services.profiles import create_profile_from_text
from scripts._checks import require_database

SAMPLES = Path(__file__).parent / "samples"
POSTING = SAMPLES / "backend_engineer.txt"
CV = SAMPLES / "profiles" / "backend_cv.txt"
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
            db.commit()
        started = datetime.now(UTC)
        posting = profile = None
        try:
            posting = create_text_posting(db, user, POSTING.read_text(encoding="utf-8"))
            t = time.perf_counter()
            run_extraction(db, llm, user, posting)
            print(f"1. Extracted {POSTING.name} in {time.perf_counter() - t:.1f} s")

            t = time.perf_counter()
            profile = create_profile_from_text(
                db, llm, user, name="Demo CV", text=CV.read_text(encoding="utf-8")
            )
            print(f"2. Structured {CV.name} in {time.perf_counter() - t:.1f} s")

            t = time.perf_counter()
            match = create_match(db, llm, user, posting, profile, today=started.date())
            print(f"3. Matched and explained in {time.perf_counter() - t:.1f} s\n")
        except LLMError as exc:
            sys.exit(f"FAILED: {exc.detail}")
        finally:
            cost = db.scalar(
                select(func.sum(LLMCall.cost_usd)).where(
                    LLMCall.user_id == user.id, LLMCall.created_at >= started
                )
            ) or Decimal(0)
            for row in (posting, profile):  # extraction, chunks and match go with them (cascade)
                if row is not None:
                    db.delete(row)
            db.commit()

        scores = match_scores(match)
        print(f"Overall: {scores.overall} / 100   (candidate has {scores.candidate_years:g} years)")
        for d in scores.dimensions:
            value = "  n/a" if d.score is None else f"{d.score:5.2f}"
            print(f"  {d.dimension.value:20} {value}  weight {d.weight:.2f}  {d.detail}")
        via = [f"{m.skill} (via {m.via})" for m in scores.matched_required if m.via]
        print(f"Matched required: {', '.join(m.skill for m in scores.matched_required)}")
        if via:
            print(f"  through related skills: {', '.join(via)}")
        print(f"Missing required: {', '.join(scores.missing_required) or 'none'}")
        print(f"Missing nice-to-have: {', '.join(scores.missing_nice_to_have) or 'none'}")
        print(f"Missing languages: {', '.join(scores.missing_languages) or 'none'}\n")
        if match.explanation:
            print("Explanation:")
            print(
                textwrap.fill(
                    match.explanation, width=96, initial_indent="  ", subsequent_indent="  "
                )
            )
        else:
            print(f"No explanation: {match.explanation_error}")
        print(f"\nTotal LLM cost for this run: about ${cost}")


if __name__ == "__main__":
    main()
