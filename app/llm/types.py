"""Provider-neutral types for talking to an LLM.

The rest of the app (tool loop, extraction, matching) uses only these, never the OpenAI SDK's
own types. That keeps the fake client in tests tiny, and swapping providers touches one file.
"""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from app.db.models import LLMCallPurpose

Role = Literal["system", "user", "assistant", "tool"]


@dataclass(frozen=True, slots=True)
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON text from the model; the tool loop parses and validates it


@dataclass(frozen=True, slots=True)
class Message:
    role: Role
    content: str | None = None
    tool_calls: tuple[ToolCall, ...] = ()  # assistant messages only
    tool_call_id: str | None = None  # tool messages only: which call this is the result of
    # Assistant messages only: the provider's own output items, sent back unchanged on the next
    # turn of a tool loop (with OpenAI: the encrypted reasoning, ADR-029). Opaque to the rest of
    # the app, and left out of equality so tests and replays can compare messages without it.
    provider_items: tuple[Mapping[str, Any], ...] = field(default=(), compare=False, repr=False)

    @classmethod
    def system(cls, content: str) -> "Message":
        return cls(role="system", content=content)

    @classmethod
    def user(cls, content: str) -> "Message":
        return cls(role="user", content=content)

    @classmethod
    def tool_result(cls, tool_call_id: str, content: str) -> "Message":
        return cls(role="tool", content=content, tool_call_id=tool_call_id)


@dataclass(frozen=True, slots=True)
class ToolSpec:
    name: str
    description: str
    parameters: Mapping[str, Any]  # JSON schema, generated from a Pydantic model (app/llm/tools.py)
    # Ask the provider to guarantee arguments that match the schema (OpenAI "strict" mode).
    # We still validate them with Pydantic: defence in depth, and other providers may not.
    strict: bool = True


@dataclass(frozen=True, slots=True)
class OutputSchema:
    """Constrains the model's final answer to JSON matching this schema (structured outputs).

    The model may still call tools first; the constraint applies to its text answer.
    """

    name: str
    schema: Mapping[str, Any]  # strict JSON schema (app/llm/schema.py)


@dataclass(frozen=True, slots=True)
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    cached_input_tokens: int = 0  # part of input_tokens, billed at a lower rate

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            cached_input_tokens=self.cached_input_tokens + other.cached_input_tokens,
        )


@dataclass(frozen=True, slots=True)
class ChatResponse:
    message: Message
    usage: Usage
    model: str  # the model that answered, often a dated snapshot of the one asked for
    finish_reason: str | None


@dataclass(frozen=True, slots=True)
class EmbeddingResponse:
    vectors: list[list[float]]
    usage: Usage
    model: str


@dataclass(frozen=True, slots=True)
class CallMeta:
    """What a call is for. Stored with every llm_calls row so cost can be broken down."""

    purpose: LLMCallPurpose
    prompt_version: str | None = None
    user_id: uuid.UUID | None = None
