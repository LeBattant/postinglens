"""The tool loop: call the model, run the tools it asks for, send the results back, repeat until it
answers. Provider-neutral: it only sees LLMClient, ToolRegistry and our own message types."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass

from app.llm.client import LLMClient
from app.llm.errors import LLMError
from app.llm.tools import ToolContext, ToolRegistry
from app.llm.types import CallMeta, Message, OutputSchema, Usage

logger = logging.getLogger(__name__)


class ToolLoopLimitError(LLMError):
    def __init__(self) -> None:
        super().__init__("The model kept calling tools without answering. Please try again.")


@dataclass(frozen=True, slots=True)
class LoopResult:
    content: str | None  # the final answer's text
    messages: list[Message]  # the whole conversation, ending with the final answer
    model: str
    model_calls: int
    tool_calls: int
    usage: Usage  # summed over every model call in the loop


def run_tool_loop(
    llm: LLMClient,
    tools: ToolRegistry,
    messages: Sequence[Message],
    context: ToolContext,
    *,
    meta: CallMeta,
    output: OutputSchema | None = None,
    max_tool_rounds: int = 3,
) -> LoopResult:
    """Run until the model answers without asking for tools.

    `max_tool_rounds` is how many times the model may ask for tools; one more call is always
    allowed for the answer. Asking for tools beyond that raises ToolLoopLimitError, which stops a
    model that loops (or a posting that talks it into looping) from running up cost and latency.
    """
    transcript = list(messages)
    usage = Usage()
    tool_calls = 0
    specs = tools.specs()

    for model_call in range(1, max_tool_rounds + 2):
        response = llm.chat(transcript, meta=meta, tools=specs, output=output)
        usage = _add(usage, response.usage)
        transcript.append(response.message)

        if not response.message.tool_calls:
            return LoopResult(
                content=response.message.content,
                messages=transcript,
                model=response.model,
                model_calls=model_call,
                tool_calls=tool_calls,
                usage=usage,
            )
        if model_call > max_tool_rounds:
            logger.warning(
                "tool loop limit reached",
                extra={"max_tool_rounds": max_tool_rounds, "tool_calls": tool_calls},
            )
            raise ToolLoopLimitError()

        # Answer every call of this round, in order: the provider expects one result per call ID.
        for call in response.message.tool_calls:
            result = tools.execute(call, context)
            transcript.append(Message.tool_result(call.id, result.content))
            tool_calls += 1

    raise AssertionError("unreachable: the loop returns or raises")  # pragma: no cover


def _add(a: Usage, b: Usage) -> Usage:
    return Usage(
        input_tokens=a.input_tokens + b.input_tokens,
        output_tokens=a.output_tokens + b.output_tokens,
        cached_input_tokens=a.cached_input_tokens + b.cached_input_tokens,
    )
