"""Check the OpenAI setup with three tiny real calls: chat, embedding, and one tool call.

    make llm-smoke

Needs OPENAI_API_KEY in `.env`. Costs a fraction of a cent. The calls are written to llm_calls
with prompt_version "smoke", so the cost tracking is checked too (needs the database running).

The tool call sends the real tool definitions, so it also checks that OpenAI accepts our strict
schemas and that what the model sends back passes our own validation.
"""

import sys

from pydantic import ValidationError
from sqlalchemy import select

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.models import LLMCall, LLMCallPurpose
from app.db.session import get_sessionmaker
from app.llm.client import get_llm_client
from app.llm.errors import LLMError
from app.llm.toolbox import LOOKUP_SKILL_ALIASES, extraction_tools
from app.llm.types import CallMeta, Message
from scripts._checks import require_database

SMOKE = "smoke"
CALLS = 3


def main() -> None:
    configure_logging("WARNING")  # the client's own log lines would repeat what is printed below
    require_database()  # before any API call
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

    tools = extraction_tools()
    print(f"Tool call (tools: {', '.join(tools.names)}):")
    reply = client.chat(
        [
            Message.system("Normalize skill names with the lookup_skill_aliases tool."),
            Message.user("Skills in the posting: Postgres, k8s, FastAPI."),
        ],
        meta=CallMeta(purpose=LLMCallPurpose.EXTRACT, prompt_version=SMOKE),
        tools=tools.specs(),
    )
    if not reply.message.tool_calls:
        print(f"  no tool call; the model answered: {reply.message.content!r}")
    for call in reply.message.tool_calls:
        print(f"  {call.name}({call.arguments})")
        if call.name == LOOKUP_SKILL_ALIASES.name:
            try:
                LOOKUP_SKILL_ALIASES.args_model.model_validate_json(call.arguments)
                print("  arguments pass our validation")
            except ValidationError as exc:
                print(f"  arguments FAIL our validation: {exc}")

    with get_sessionmaker()() as db:
        rows = db.scalars(
            select(LLMCall)
            .where(LLMCall.prompt_version == SMOKE)
            .order_by(LLMCall.created_at.desc())
            .limit(CALLS)
        ).all()
    print("Recorded in llm_calls:")
    for row in reversed(rows):
        status = f"{row.purpose.value:8} {row.status.value:5} {row.latency_ms:6} ms"
        print(f"  {status}  ${row.cost_usd}  {row.model}")
    if not rows:
        print("  nothing: is the database running and migrated? (make up migrate)")


if __name__ == "__main__":
    main()
