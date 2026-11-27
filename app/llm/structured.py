"""A structured answer from the model: tool loop, validation into a Pydantic model, and one
repair attempt. Shared by posting extraction and profile structuring."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError

from app.llm.errors import LLMError
from app.llm.schema import strict_json_schema
from app.llm.tool_loop import LoopResult, run_tool_loop
from app.llm.tools import ToolContext, ToolRegistry
from app.llm.types import CallMeta, Message, OutputSchema, Usage

logger = logging.getLogger(__name__)

REPAIR_MESSAGE = (
    "Your answer is not valid: {errors}\nReply again with the complete, corrected JSON object only."
)


class InvalidOutputError(LLMError):
    """The model's answer was still invalid after one repair attempt (502)."""

    def __init__(self, detail: str, errors: str) -> None:
        super().__init__(detail)
        self.errors = errors  # field-level summary, safe to store (no provider text)


@dataclass(frozen=True, slots=True)
class StructuredResult[T: BaseModel]:
    value: T
    model: str
    model_calls: int
    tool_calls: int
    repaired: bool
    usage: Usage


def output_schema(name: str, model: type[BaseModel]) -> OutputSchema:
    return OutputSchema(name=name, schema=strict_json_schema(model))


def run_structured[T: BaseModel](
    context: ToolContext,
    model: type[T],
    messages: Sequence[Message],
    *,
    meta: CallMeta,
    output: OutputSchema,
    tools: ToolRegistry,
    max_tool_rounds: int,
    invalid_detail: str,
) -> StructuredResult[T]:
    def loop(conversation: list[Message], rounds: int) -> LoopResult:
        return run_tool_loop(
            context.llm,
            tools,
            conversation,
            context,
            meta=meta,
            output=output,
            max_tool_rounds=rounds,
        )

    first = loop(list(messages), max_tool_rounds)
    try:
        return _result(model.model_validate_json(_text(first.content)), first, None)
    except ValueError as exc:
        # One repair attempt, with the exact errors, in the same conversation. Only one: a model
        # that fails twice rarely gets it right the third time, and every try costs seconds.
        errors = summarize(exc)
        logger.warning("model answer invalid, asking for a repair", extra={"errors": errors})
        repair = [*first.messages, Message.user(REPAIR_MESSAGE.format(errors=errors))]
        second = loop(repair, 1)
        try:
            return _result(model.model_validate_json(_text(second.content)), second, first)
        except ValueError as repair_exc:
            raise InvalidOutputError(invalid_detail, summarize(repair_exc)) from repair_exc


def _result[T: BaseModel](
    value: T, final: LoopResult, before: LoopResult | None
) -> StructuredResult[T]:
    if before is None:
        return StructuredResult(
            value=value,
            model=final.model,
            model_calls=final.model_calls,
            tool_calls=final.tool_calls,
            repaired=False,
            usage=final.usage,
        )
    return StructuredResult(
        value=value,
        model=final.model,
        model_calls=before.model_calls + final.model_calls,
        tool_calls=before.tool_calls + final.tool_calls,
        repaired=True,
        usage=before.usage + final.usage,
    )


def _text(content: str | None) -> str:
    if not content or not content.strip():
        raise ValueError("the answer was empty")
    return content


def summarize(exc: ValueError) -> str:
    """Field-level errors the model can act on, e.g. "years_of_experience: min (5) is greater
    than max (2)". Never includes the invalid input itself."""
    if isinstance(exc, ValidationError):
        return "; ".join(
            f"{'.'.join(str(p) for p in e['loc']) or 'answer'}: {e['msg']}"
            for e in exc.errors(include_url=False, include_input=False)[:10]
        )
    return str(exc)
