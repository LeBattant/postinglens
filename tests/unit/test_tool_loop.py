"""The tool loop with a scripted fake model and dummy tools (no database, no network)."""

import json
from unittest.mock import MagicMock

import pytest
from pydantic import BaseModel, Field

from app.db.models import LLMCallPurpose
from app.llm.errors import LLMError
from app.llm.tool_loop import ToolLoopLimitError, run_tool_loop
from app.llm.tools import Tool, ToolArgs, ToolContext, ToolRegistry
from app.llm.types import CallMeta, Message, OutputSchema, Usage
from tests.fakes import FakeLLMClient, answer, tool_calls

META = CallMeta(purpose=LLMCallPurpose.EXTRACT, prompt_version="extract_v1")
START = [Message.system("You extract."), Message.user("<posting>...</posting>")]


class AddArgs(ToolArgs):
    a: int = Field(description="First number.")
    b: int = Field(description="Second number.")


class Sum(BaseModel):
    sum: int


def _crash(args: AddArgs, ctx: ToolContext) -> Sum:
    raise RuntimeError("boom")


TOOLS = ToolRegistry(
    [
        Tool(
            name="add",
            description="Add.",
            args_model=AddArgs,
            handler=lambda a, c: Sum(sum=a.a + a.b),
        ),
        Tool(name="crash", description="Always fails.", args_model=AddArgs, handler=_crash),
    ]
)
CONTEXT = ToolContext(db=MagicMock(), user=MagicMock(), llm=MagicMock())


def _run(llm: FakeLLMClient, **kwargs: object):  # type: ignore[no-untyped-def]
    return run_tool_loop(llm, TOOLS, START, CONTEXT, meta=META, **kwargs)  # type: ignore[arg-type]


def _tool_results(messages: list[Message]) -> list[tuple[str | None, dict[str, object]]]:
    return [(m.tool_call_id, json.loads(m.content or "")) for m in messages if m.role == "tool"]


def test_answer_without_tools() -> None:
    llm = FakeLLMClient([answer('{"ok": true}')])

    result = _run(llm)

    assert result.content == '{"ok": true}'
    assert (result.model_calls, result.tool_calls) == (1, 0)
    assert result.messages == [*START, Message(role="assistant", content='{"ok": true}')]


def test_tool_call_then_answer() -> None:
    llm = FakeLLMClient([tool_calls(("add", {"a": 2, "b": 3})), answer("done")])

    result = _run(llm)

    assert result.content == "done"
    assert (result.model_calls, result.tool_calls) == (2, 1)
    assert _tool_results(result.messages) == [("call_1", {"sum": 5})]
    # The second request carries the assistant's tool call and our result, in that order.
    second = llm.chat_requests[1].messages
    assert [m.role for m in second] == ["system", "user", "assistant", "tool"]


def test_several_tool_calls_in_one_turn_are_all_answered_in_order() -> None:
    llm = FakeLLMClient(
        [tool_calls(("add", {"a": 1, "b": 1}), ("add", {"a": 2, "b": 2})), answer("done")]
    )

    result = _run(llm)

    assert _tool_results(result.messages) == [("call_1", {"sum": 2}), ("call_2", {"sum": 4})]
    assert (result.model_calls, result.tool_calls) == (2, 2)


@pytest.mark.parametrize(
    ("call", "error"),
    [
        (("subtract", {"a": 1, "b": 1}), "Unknown tool 'subtract'"),
        (("add", '{"a": 1,'), "not valid JSON"),
        (("add", {"a": "one", "b": 1}), "Invalid arguments"),
        (("crash", {"a": 1, "b": 1}), "The tool 'crash' failed"),
    ],
    ids=["unknown-tool", "malformed-json", "invalid-args", "tool-raises"],
)
def test_bad_tool_calls_become_results_and_the_loop_continues(
    call: tuple[str, object], error: str
) -> None:
    llm = FakeLLMClient([tool_calls(call), answer("done anyway")])  # type: ignore[arg-type]

    result = _run(llm)

    assert result.content == "done anyway"
    ((_, body),) = _tool_results(result.messages)
    assert error in str(body["error"])


def test_max_tool_rounds_stops_a_looping_model() -> None:
    llm = FakeLLMClient([tool_calls(("add", {"a": 1, "b": 1})) for _ in range(5)])

    with pytest.raises(ToolLoopLimitError) as exc_info:
        _run(llm, max_tool_rounds=2)

    assert len(llm.chat_requests) == 3  # 2 allowed tool rounds + the one that broke the limit
    assert isinstance(exc_info.value, LLMError)
    assert exc_info.value.status == 502


def test_using_exactly_max_tool_rounds_is_fine() -> None:
    llm = FakeLLMClient(
        [tool_calls(("add", {"a": 1, "b": 1})), tool_calls(("add", {"a": 2, "b": 2})), answer("ok")]
    )

    result = _run(llm, max_tool_rounds=2)

    assert (result.content, result.model_calls, result.tool_calls) == ("ok", 3, 2)


def test_every_call_gets_tools_output_schema_and_meta() -> None:
    output = OutputSchema(name="x", schema={"type": "object"})
    llm = FakeLLMClient([tool_calls(("add", {"a": 1, "b": 1})), answer("{}")])

    _run(llm, output=output)

    for request in llm.chat_requests:
        assert [t.name for t in request.tools] == ["add", "crash"]
        assert request.output == output
        assert request.meta == META


def test_usage_is_summed_and_model_comes_from_the_last_call() -> None:
    llm = FakeLLMClient(
        [
            tool_calls(("add", {"a": 1, "b": 1})),
            answer("{}", usage=Usage(500, 80, cached_input_tokens=300)),
        ]
    )

    result = _run(llm)

    assert result.usage == Usage(input_tokens=600, output_tokens=100, cached_input_tokens=300)
    assert result.model == "fake-model"


def test_the_callers_message_list_is_not_modified() -> None:
    messages = list(START)
    llm = FakeLLMClient([tool_calls(("add", {"a": 1, "b": 1})), answer("{}")])

    run_tool_loop(llm, TOOLS, messages, CONTEXT, meta=META)

    assert messages == START


def test_provider_errors_propagate() -> None:
    llm = FakeLLMClient([LLMError()])

    with pytest.raises(LLMError):
        _run(llm)
