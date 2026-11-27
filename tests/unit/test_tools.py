import json
from typing import Any, Literal
from unittest.mock import MagicMock

import pytest
from pydantic import BaseModel, Field

from app.llm.toolbox import extraction_tools, matching_tools
from app.llm.tools import (
    MAX_RESULT_CHARS,
    Tool,
    ToolArgs,
    ToolContext,
    ToolFailure,
    ToolRegistry,
)
from app.llm.types import ToolCall


class EchoArgs(ToolArgs):
    text: str = Field(max_length=20, description="Text to echo.")
    times: int = Field(ge=1, le=3, description="How often.")
    mode: Literal["plain", "loud"] | None = Field(description="Optional style.")


class EchoResult(BaseModel):
    echoed: str


def _echo(args: EchoArgs, ctx: ToolContext) -> EchoResult:
    text = args.text.upper() if args.mode == "loud" else args.text
    return EchoResult(echoed=" ".join([text] * args.times))


ECHO = Tool(name="echo", description="Echo text back.", args_model=EchoArgs, handler=_echo)

CONTEXT = ToolContext(db=MagicMock(), user=MagicMock(), llm=MagicMock())


def _call(name: str, arguments: str | dict[str, Any]) -> ToolCall:
    raw = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return ToolCall(id="call_1", name=name, arguments=raw)


def _run(registry: ToolRegistry, name: str, arguments: str | dict[str, Any]) -> dict[str, Any]:
    result = registry.execute(_call(name, arguments), CONTEXT)
    body: dict[str, Any] = json.loads(result.content)
    assert result.is_error == ("error" in body)
    return body


# --- schema --------------------------------------------------------------------------------


def test_schema_is_generated_from_the_args_model() -> None:
    assert ECHO.spec().parameters == {
        "type": "object",
        "additionalProperties": False,
        "required": ["text", "times", "mode"],
        "properties": {
            "text": {"type": "string", "maxLength": 20, "description": "Text to echo."},
            "times": {"type": "integer", "minimum": 1, "maximum": 3, "description": "How often."},
            "mode": {
                "anyOf": [{"type": "string", "enum": ["plain", "loud"]}, {"type": "null"}],
                "description": "Optional style.",
            },
        },
    }
    assert ECHO.spec().strict is True


def test_a_field_named_title_is_kept() -> None:
    class Args(ToolArgs):
        title: str = Field(description="A job title.")

    tool = Tool(
        name="t", description="d", args_model=Args, handler=lambda a, c: EchoResult(echoed="")
    )

    assert "title" in tool.parameters["properties"]
    assert tool.parameters["required"] == ["title"]


def test_args_with_defaults_are_rejected_at_definition() -> None:
    class Args(ToolArgs):
        limit: int = 3

    with pytest.raises(ValueError, match="strict mode needs every field to be required"):
        Tool(name="t", description="d", args_model=Args, handler=lambda a, c: EchoResult(echoed=""))


def test_args_allowing_extra_fields_are_rejected_at_definition() -> None:
    class Loose(BaseModel):  # not a ToolArgs: extra fields allowed
        x: int

    with pytest.raises(ValueError, match="forbid extra fields"):
        Tool(
            name="t", description="d", args_model=Loose, handler=lambda a, c: EchoResult(echoed="")
        )  # type: ignore[arg-type]


@pytest.mark.parametrize("name", ["has space", "", "x" * 65, "dots.not.allowed"])
def test_invalid_tool_names_are_rejected(name: str) -> None:
    with pytest.raises(ValueError, match="invalid tool name"):
        Tool(name=name, description="d", args_model=EchoArgs, handler=_echo)


def test_duplicate_names_are_rejected() -> None:
    with pytest.raises(ValueError, match="already registered"):
        ToolRegistry([ECHO, ECHO])


# --- execution -----------------------------------------------------------------------------


def test_valid_call_returns_the_handler_output_as_json() -> None:
    registry = ToolRegistry([ECHO])

    assert _run(registry, "echo", {"text": "hi", "times": 2, "mode": "loud"}) == {"echoed": "HI HI"}


def test_unknown_tool_lists_the_available_ones() -> None:
    body = _run(ToolRegistry([ECHO]), "delete_everything", {})

    assert body["error"] == "Unknown tool 'delete_everything'. Available tools: echo."


def test_malformed_json_is_an_error_result() -> None:
    assert _run(ToolRegistry([ECHO]), "echo", '{"text": "hi", ')["error"] == (
        "The arguments are not valid JSON."
    )


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (
            {"text": "hi", "times": 9, "mode": None},
            "times: Input should be less than or equal to 3",
        ),
        ({"text": "hi", "mode": None}, "times: Field required"),
        ({"text": "hi", "times": 1, "mode": "whisper"}, "mode"),
        ({"text": "hi", "times": 1, "mode": None, "user_id": "x"}, "user_id: Extra inputs"),
    ],
    ids=["out-of-range", "missing", "bad-enum", "extra-field"],
)
def test_invalid_arguments_explain_what_is_wrong(arguments: dict[str, Any], message: str) -> None:
    body = _run(ToolRegistry([ECHO]), "echo", arguments)

    assert body["error"].startswith("Invalid arguments: ")
    assert message in body["error"]


def test_handler_crash_is_an_error_result_without_internals(
    caplog: pytest.LogCaptureFixture,
) -> None:
    def crash(args: EchoArgs, ctx: ToolContext) -> EchoResult:
        raise RuntimeError("connection to db.internal:5432 refused")

    registry = ToolRegistry(
        [Tool(name="crash", description="d", args_model=EchoArgs, handler=crash)]
    )

    body = _run(registry, "crash", {"text": "hi", "times": 1, "mode": None})

    assert body["error"] == "The tool 'crash' failed. Continue without its result."
    assert "db.internal" in caplog.text  # in our logs...
    assert "db.internal" not in json.dumps(body)  # ...but not in what the model sees


def test_tool_failure_message_is_passed_to_the_model() -> None:
    def refuse(args: EchoArgs, ctx: ToolContext) -> EchoResult:
        raise ToolFailure("No candidate profile is available for this task.")

    registry = ToolRegistry(
        [Tool(name="refuse", description="d", args_model=EchoArgs, handler=refuse)]
    )

    body = _run(registry, "refuse", {"text": "hi", "times": 1, "mode": None})

    assert body == {"error": "No candidate profile is available for this task."}


def test_large_results_are_truncated() -> None:
    class Big(BaseModel):
        data: str

    tool = Tool(
        name="big",
        description="d",
        args_model=EchoArgs,
        handler=lambda a, c: Big(data="x" * 10_000),
    )

    result = ToolRegistry([tool]).execute(
        _call("big", {"text": "a", "times": 1, "mode": None}), CONTEXT
    )

    assert len(result.content) == MAX_RESULT_CHARS


# --- the real toolboxes --------------------------------------------------------------------


def test_extraction_and_matching_get_the_right_tools() -> None:
    assert extraction_tools().names == ["lookup_skill_aliases", "search_similar_postings"]
    assert matching_tools().names == ["lookup_skill_aliases", "get_profile_section"]


def test_no_tool_lets_the_model_choose_whose_data_to_read() -> None:
    # Ownership comes from ToolContext. A user_id/owner argument would let a prompt-injected
    # posting point a tool at another user's data.
    for registry in (extraction_tools(), matching_tools()):
        for spec in registry.specs():
            assert not {"user_id", "owner", "profile_id"} & set(spec.parameters["properties"])
