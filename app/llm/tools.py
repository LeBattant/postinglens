"""Tool registry: tools the model may call during a tool loop.

A tool is a name, a description, a Pydantic model for its arguments and a handler. The JSON schema
the model sees is generated from the Pydantic model, never written by hand, so the schema and the
validation can never disagree.

Running a tool never raises into the tool loop. Unknown tools, malformed JSON, invalid arguments
and handler crashes all come back as an error result the model can read and react to.
"""

import json
import logging
import re
import time
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy.orm import Session

from app.db.models import User
from app.llm.client import LLMClient
from app.llm.types import ToolCall, ToolSpec

logger = logging.getLogger(__name__)

# OpenAI's limit for function names.
_VALID_NAME = re.compile(r"[a-zA-Z0-9_-]{1,64}")
# Tool output goes back into the prompt: cap it so one tool cannot flood the context window.
MAX_RESULT_CHARS = 4_000


class ToolArgs(BaseModel):
    """Base class for tool arguments.

    `extra="forbid"` puts `additionalProperties: false` in the schema, as OpenAI's strict mode
    requires. Fields must not have defaults: strict mode needs every field to be required (use
    `X | None` for "optional").
    """

    model_config = ConfigDict(extra="forbid", frozen=True)


@dataclass(frozen=True, slots=True)
class ToolContext:
    """What a handler may use. It comes from the request, never from the model's arguments.

    The owner, posting and profile are fixed by our code. A tool can therefore only read the
    current user's data, whatever a prompt-injected posting asks the model to send.
    """

    db: Session
    user: User
    llm: LLMClient
    posting_id: uuid.UUID | None = None
    profile_id: uuid.UUID | None = None


class ToolFailure(Exception):
    """Raised by a handler for an expected failure. Its message is shown to the model as is,
    so it must be safe to show: no SQL, no IDs of other users, no internals."""


@dataclass(frozen=True, slots=True)
class ToolResult:
    content: str  # JSON text sent back to the model
    is_error: bool = False


Handler = Callable[[Any, ToolContext], BaseModel]


@dataclass(frozen=True, slots=True)
class Tool:
    name: str
    description: str
    args_model: type[ToolArgs]
    handler: Handler  # (validated args, context) -> a Pydantic model, sent as JSON

    def __post_init__(self) -> None:
        if not _VALID_NAME.fullmatch(self.name):
            raise ValueError(f"invalid tool name {self.name!r}")
        _check_strict(self.parameters, path=self.name)

    @property
    def parameters(self) -> dict[str, Any]:
        schema: dict[str, Any] = _without_titles(self.args_model.model_json_schema())
        return schema

    def spec(self) -> ToolSpec:
        return ToolSpec(name=self.name, description=self.description, parameters=self.parameters)


class ToolRegistry:
    def __init__(self, tools: Iterable[Tool] = ()) -> None:
        self._tools: dict[str, Tool] = {}
        for tool in tools:
            self.register(tool)

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool {tool.name!r} is already registered")
        self._tools[tool.name] = tool

    @property
    def names(self) -> list[str]:
        return list(self._tools)

    def specs(self) -> list[ToolSpec]:
        # Registration order, so the request (and the provider's prompt cache) is stable.
        return [tool.spec() for tool in self._tools.values()]

    def execute(self, call: ToolCall, context: ToolContext) -> ToolResult:
        start = time.perf_counter()
        result = self._execute(call, context)
        logger.info(
            "tool call",
            extra={
                "tool": call.name,
                "status": "error" if result.is_error else "ok",
                "duration_ms": round((time.perf_counter() - start) * 1000, 1),
            },
        )
        return result

    def _execute(self, call: ToolCall, context: ToolContext) -> ToolResult:
        tool = self._tools.get(call.name)
        if tool is None:
            return _error(f"Unknown tool {call.name!r}. Available tools: {', '.join(self.names)}.")
        try:
            raw = json.loads(call.arguments or "{}")
        except json.JSONDecodeError:
            return _error("The arguments are not valid JSON.")
        try:
            args = tool.args_model.model_validate(raw)
        except ValidationError as exc:
            return _error(f"Invalid arguments: {_summarize(exc)}")
        try:
            output = tool.handler(args, context)
        except ToolFailure as exc:
            return _error(str(exc))
        except Exception:
            # The model gets a generic message; the traceback (SQL, hosts) stays in our logs.
            logger.exception("tool handler failed", extra={"tool": call.name})
            return _error(f"The tool {call.name!r} failed. Continue without its result.")
        content = output.model_dump_json()
        if len(content) > MAX_RESULT_CHARS:
            logger.warning(
                "tool result truncated", extra={"tool": call.name, "chars": len(content)}
            )
            content = content[:MAX_RESULT_CHARS]
        return ToolResult(content=content)


def _error(message: str) -> ToolResult:
    return ToolResult(content=json.dumps({"error": message}), is_error=True)


def _summarize(exc: ValidationError) -> str:
    """Field-level messages the model can act on, e.g. "limit: Input should be <= 5"."""
    parts = []
    for error in exc.errors(include_url=False, include_input=False)[:5]:
        location = ".".join(str(part) for part in error["loc"]) or "arguments"
        parts.append(f"{location}: {error['msg']}")
    return "; ".join(parts)


def _without_titles(schema: Any) -> Any:
    """Drop Pydantic's auto-generated "title" keys: noise for the model, and tokens on every call.

    Only schema keywords are removed. A property that is literally named "title" stays.
    """
    if isinstance(schema, dict):
        cleaned = {}
        for key, value in schema.items():
            if key == "title" and isinstance(value, str):
                continue
            if key in ("properties", "$defs") and isinstance(value, dict):
                cleaned[key] = {name: _without_titles(sub) for name, sub in value.items()}
            else:
                cleaned[key] = _without_titles(value)
        return cleaned
    if isinstance(schema, list):
        return [_without_titles(item) for item in schema]
    return schema


def _check_strict(schema: Any, path: str) -> None:
    """Fail at import time if a schema would be rejected by OpenAI's strict mode."""
    if isinstance(schema, dict):
        if schema.get("type") == "object" or "properties" in schema:
            properties = schema.get("properties", {})
            if schema.get("additionalProperties") is not False:
                raise ValueError(f"{path}: objects must forbid extra fields (use ToolArgs)")
            missing = set(properties) - set(schema.get("required", []))
            if missing:
                raise ValueError(
                    f"{path}: fields {sorted(missing)} have defaults; strict mode needs every "
                    "field to be required (use `X | None` without a default)"
                )
        if "default" in schema:
            raise ValueError(f"{path}: defaults are not allowed in strict tool schemas")
        for key, value in schema.items():
            _check_strict(value, f"{path}.{key}")
    elif isinstance(schema, list):
        for index, item in enumerate(schema):
            _check_strict(item, f"{path}[{index}]")
