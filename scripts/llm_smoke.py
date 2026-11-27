"""Check the OpenAI setup with two tiny real calls (one chat, one embedding).

    make llm-smoke

Needs OPENAI_API_KEY in `.env`. Costs a fraction of a cent. Both calls are written to llm_calls
with prompt_version "smoke", so the cost tracking is checked too (needs the database running).
"""

import sys

from sqlalchemy import select

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.models import LLMCall, LLMCallPurpose
from app.db.session import get_sessionmaker
from app.llm.client import get_llm_client
from app.llm.errors import LLMError
from app.llm.types import CallMeta, Message

SMOKE = "smoke"


def main() -> None:
    configure_logging("WARNING")  # the client's own log lines would repeat what is printed below
    settings = get_settings()
    try:
        client = get_llm_client()
    except LLMError:
        sys.exit("OPENAI_API_KEY is not set. Add it to .env (see .env.example) and run again.")

    effort = settings.openai_reasoning_effort
    print(f"Chat model: {settings.openai_chat_model} (reasoning effort: {effort})")
    chat = client.chat(
        [Message.user("Reply with exactly one word: ok")],
        meta=CallMeta(purpose=LLMCallPurpose.EXTRACT, prompt_version=SMOKE),
    )
    print(f"  answer:  {chat.message.content!r} from {chat.model}")
    print(f"  tokens:  {chat.usage.input_tokens} in, {chat.usage.output_tokens} out")

    embedding = client.embed(
        ["Senior Python engineer"],
        meta=CallMeta(purpose=LLMCallPurpose.EMBED, prompt_version=SMOKE),
    )
    print(f"Embedding model: {embedding.model}")
    print(
        f"  vector:  {len(embedding.vectors[0])} dimensions, {embedding.usage.input_tokens} tokens"
    )

    with get_sessionmaker()() as db:
        rows = db.scalars(
            select(LLMCall)
            .where(LLMCall.prompt_version == SMOKE)
            .order_by(LLMCall.created_at.desc())
            .limit(2)
        ).all()
    print("Recorded in llm_calls:")
    for row in reversed(rows):
        status = f"{row.purpose.value:8} {row.status.value:5} {row.latency_ms:6} ms"
        print(f"  {status}  ${row.cost_usd}  {row.model}")
    if not rows:
        print("  nothing: is the database running and migrated? (make up migrate)")


if __name__ == "__main__":
    main()
