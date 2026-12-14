"""The LLM client: an interface the app depends on, and its OpenAI implementation.

`OpenAIClient` adds what every call needs: a timeout, retries with backoff on rate limits and
server errors, a log line, and an llm_calls row with tokens, latency and estimated cost.

Chat goes through OpenAI's Responses API (ADR-029): current models refuse function tools with
reasoning on Chat Completions. Calls are stateless (`store=False`): the whole transcript is sent
each time, and nothing is kept on OpenAI's side to continue from. The model's reasoning comes
back encrypted and is sent back with the transcript, so a tool loop does not lose it.
"""

import logging
import time
from collections.abc import Callable, Sequence
from functools import lru_cache
from typing import Any, Protocol, cast

import openai
from openai.types.responses import (
    FunctionToolParam,
    Response,
    ResponseInputItemParam,
    ResponseTextConfigParam,
    ResponseUsage,
)
from openai.types.shared_params import Reasoning
from tenacity import (
    RetryCallState,
    Retrying,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from app.core.config import Settings, get_settings
from app.core.logging import request_id_var
from app.db.models import EMBEDDING_DIM, LLMCallStatus
from app.db.session import get_sessionmaker
from app.llm.errors import LLMError
from app.llm.pricing import estimate_cost
from app.llm.recorder import CallRecord, CallRecorder, DbCallRecorder
from app.llm.types import (
    CallMeta,
    ChatResponse,
    EmbeddingResponse,
    Message,
    OutputSchema,
    ToolCall,
    ToolSpec,
    Usage,
)

logger = logging.getLogger(__name__)

# Worth retrying: rate limits (429), server errors (5xx), timeouts and dropped connections.
# Everything else (400 bad request, 401 bad key, 404 unknown model) fails the same way again.
RETRYABLE = (openai.RateLimitError, openai.InternalServerError, openai.APIConnectionError)
MAX_WAIT_SECONDS = 20.0


class LLMClient(Protocol):
    embedding_model: str  # stored with every chunk, to detect a model change

    def chat(
        self,
        messages: Sequence[Message],
        *,
        meta: CallMeta,
        tools: Sequence[ToolSpec] = (),
        output: OutputSchema | None = None,
    ) -> ChatResponse: ...

    def embed(self, texts: Sequence[str], *, meta: CallMeta) -> EmbeddingResponse: ...


class OpenAIClient:
    def __init__(
        self,
        *,
        client: openai.OpenAI,
        chat_model: str,
        embedding_model: str,
        recorder: CallRecorder,
        reasoning_effort: str | None = None,
        max_attempts: int = 4,
        sleep: Callable[[float], None] = time.sleep,  # tests pass a fake, so retries are instant
    ) -> None:
        self._client = client
        self.chat_model = chat_model
        self.embedding_model = embedding_model
        self._recorder = recorder
        self._reasoning_effort = reasoning_effort
        self._max_attempts = max_attempts
        self._sleep = sleep

    def chat(
        self,
        messages: Sequence[Message],
        *,
        meta: CallMeta,
        tools: Sequence[ToolSpec] = (),
        output: OutputSchema | None = None,
    ) -> ChatResponse:
        reasoning = self._reasoning_effort is not None
        response = self._call(
            meta,
            self.chat_model,
            lambda: self._client.responses.create(
                model=self.chat_model,
                input=[item for m in messages for item in _input_items(m)],
                tools=[_tool_param(t) for t in tools] if tools else openai.omit,
                reasoning=_reasoning(self._reasoning_effort) if reasoning else openai.omit,
                # Encrypted reasoning, to send back next turn: with store=False there is no
                # server-side copy to refer to instead.
                include=["reasoning.encrypted_content"] if reasoning else openai.omit,
                text=_text_config(output) if output else openai.omit,
                store=False,
            ),
            usage_of=lambda r: _usage(r.usage),
            model_of=lambda r: r.model,
        )
        tool_calls = tuple(
            ToolCall(id=item.call_id, name=item.name, arguments=item.arguments)
            for item in response.output
            if item.type == "function_call"  # we only define function tools
        )
        texts = [
            part.text
            for item in response.output
            if item.type == "message"
            for part in item.content
            if part.type == "output_text"  # a refusal leaves the answer empty
        ]
        return ChatResponse(
            message=Message(
                role="assistant",
                content="".join(texts) if texts else None,
                tool_calls=tool_calls,
                provider_items=tuple(
                    item.model_dump(mode="json", exclude_none=True) for item in response.output
                ),
            ),
            usage=_usage(response.usage),
            model=response.model,
            finish_reason=_finish_reason(response, has_tool_calls=bool(tool_calls)),
        )

    def embed(self, texts: Sequence[str], *, meta: CallMeta) -> EmbeddingResponse:
        if not texts:
            return EmbeddingResponse(vectors=[], usage=Usage(), model=self.embedding_model)
        response = self._call(
            meta,
            self.embedding_model,
            lambda: self._client.embeddings.create(
                model=self.embedding_model, input=list(texts), dimensions=EMBEDDING_DIM
            ),
            usage_of=lambda r: Usage(input_tokens=r.usage.prompt_tokens),
            model_of=lambda r: r.model,
        )
        vectors = [d.embedding for d in sorted(response.data, key=lambda d: d.index)]
        # The chunks.embedding column has a fixed size: catch a mismatch here, with a clear error,
        # rather than as a database error later.
        if len(vectors) != len(texts) or any(len(v) != EMBEDDING_DIM for v in vectors):
            logger.error(
                "unexpected embedding shape",
                extra={"expected": [len(texts), EMBEDDING_DIM], "count": len(vectors)},
            )
            raise LLMError("The embedding service returned an unexpected result.")
        return EmbeddingResponse(
            vectors=vectors,
            usage=Usage(input_tokens=response.usage.prompt_tokens),
            model=response.model,
        )

    def _call[T](
        self,
        meta: CallMeta,
        model: str,
        send: Callable[[], T],
        *,
        usage_of: Callable[[T], Usage],
        model_of: Callable[[T], str],
    ) -> T:
        retrying = Retrying(
            stop=stop_after_attempt(self._max_attempts),
            wait=_wait,
            retry=retry_if_exception_type(RETRYABLE),
            sleep=self._sleep,
            reraise=True,
        )
        try:
            for attempt in retrying:
                with attempt:
                    return self._attempt(meta, model, send, usage_of, model_of, attempt.retry_state)
        except openai.APIError as exc:
            # The client gets a generic 502; the specifics are in the log and the llm_calls row.
            raise LLMError() from exc
        raise AssertionError("unreachable: Retrying either returns or raises")  # pragma: no cover

    def _attempt[T](
        self,
        meta: CallMeta,
        model: str,
        send: Callable[[], T],
        usage_of: Callable[[T], Usage],
        model_of: Callable[[T], str],
        state: RetryCallState,
    ) -> T:
        start = time.perf_counter()
        try:
            result = send()
        except openai.APIError as exc:
            self._record(meta, model, Usage(), start, state, error=_describe(exc))
            raise
        self._record(meta, model_of(result), usage_of(result), start, state)
        return result

    def _record(
        self,
        meta: CallMeta,
        model: str,
        usage: Usage,
        start: float,
        state: RetryCallState,
        *,
        error: str | None = None,
    ) -> None:
        latency_ms = round((time.perf_counter() - start) * 1000)
        cost = estimate_cost(model, usage)
        status = LLMCallStatus.ERROR if error else LLMCallStatus.OK
        logger.log(
            logging.WARNING if error else logging.INFO,
            "llm call",
            extra={
                "purpose": meta.purpose.value,
                "prompt_version": meta.prompt_version,
                "model": model,
                "status": status.value,
                "attempt": state.attempt_number,
                "input_tokens": usage.input_tokens,
                "cached_input_tokens": usage.cached_input_tokens,
                "output_tokens": usage.output_tokens,
                "latency_ms": latency_ms,
                "cost_usd": str(cost),
                "error": error,
            },
        )
        self._recorder.record(
            CallRecord(
                meta=meta,
                model=model,
                status=status,
                usage=usage,
                latency_ms=latency_ms,
                cost_usd=cost,
                request_id=request_id_var.get(),
                error=error,
            )
        )


def _wait(state: RetryCallState) -> float:
    """Honour a numeric Retry-After from the API; otherwise exponential backoff with jitter."""
    exc = state.outcome.exception() if state.outcome else None
    if isinstance(exc, openai.APIStatusError):
        retry_after = exc.response.headers.get("retry-after", "")
        try:
            return min(max(float(retry_after), 0.0), MAX_WAIT_SECONDS)
        except ValueError:
            pass  # absent, or an HTTP date: fall back to backoff
    return float(wait_exponential_jitter(initial=1, max=MAX_WAIT_SECONDS)(state))


def _describe(exc: openai.APIError) -> str:
    """E.g. "RateLimitError (429): Rate limit reached", for logs and llm_calls.error."""
    status = getattr(exc, "status_code", None)
    prefix = f"{type(exc).__name__} ({status})" if status else type(exc).__name__
    # Prefer the API's own message: the SDK's `message` repeats the status code, and a non-JSON
    # body (a proxy's HTML error page) should not end up in the database.
    body = exc.body
    detail = body.get("message") if isinstance(body, dict) else None
    return f"{prefix}: {detail or exc.message}"[:500]


def _usage(usage: ResponseUsage | None) -> Usage:
    if usage is None:
        return Usage()
    return Usage(
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        cached_input_tokens=usage.input_tokens_details.cached_tokens or 0,
    )


def _finish_reason(response: Response, *, has_tool_calls: bool) -> str | None:
    """Chat Completions' vocabulary, which the rest of the app (and old recordings) use."""
    if response.status == "incomplete":
        reason = response.incomplete_details.reason if response.incomplete_details else None
        return "length" if reason == "max_output_tokens" else reason
    return "tool_calls" if has_tool_calls else "stop"


def _input_items(message: Message) -> list[ResponseInputItemParam]:
    content = message.content or ""
    match message.role:
        case "system" | "user":
            return [{"role": message.role, "content": content}]
        case "tool":
            return [
                {
                    "type": "function_call_output",
                    "call_id": message.tool_call_id or "",
                    "output": content,
                }
            ]
        case "assistant":
            # The model's own output items, reasoning included, exactly as it sent them.
            if message.provider_items:
                return [cast(ResponseInputItemParam, dict(i)) for i in message.provider_items]
            items: list[ResponseInputItemParam] = []
            if message.content is not None:
                items.append({"role": "assistant", "content": message.content})
            items.extend(
                {
                    "type": "function_call",
                    "call_id": call.id,
                    "name": call.name,
                    "arguments": call.arguments,
                }
                for call in message.tool_calls
            )
            return items


def _tool_param(tool: ToolSpec) -> FunctionToolParam:
    return {
        "type": "function",
        "name": tool.name,
        "description": tool.description,
        "parameters": dict(tool.parameters),
        "strict": tool.strict,
    }


def _text_config(output: OutputSchema) -> ResponseTextConfigParam:
    return {
        "format": {
            "type": "json_schema",
            "name": output.name,
            "schema": dict(output.schema),
            "strict": True,
        }
    }


def _reasoning(effort: str | None) -> Reasoning:
    return {"effort": cast(Any, effort)}


@lru_cache
def get_llm_client() -> LLMClient:
    """FastAPI dependency. Built once per process; tests override it with a fake."""
    return build_llm_client(get_settings())


def build_llm_client(settings: Settings) -> OpenAIClient:
    """A client for the given settings. The eval uses it to try another model or effort."""
    if settings.openai_api_key is None:
        logger.error("OPENAI_API_KEY is not set")
        raise LLMError("The language model is not configured.")
    return OpenAIClient(
        # max_retries=0: retries happen in OpenAIClient, where each attempt is logged and
        # recorded. Leaving the SDK's own retries on would multiply the attempts.
        client=openai.OpenAI(
            api_key=settings.openai_api_key.get_secret_value(),
            timeout=settings.openai_timeout_seconds,
            max_retries=0,
        ),
        chat_model=settings.openai_chat_model,
        embedding_model=settings.openai_embedding_model,
        recorder=DbCallRecorder(get_sessionmaker()),
        reasoning_effort=settings.openai_reasoning_effort,
        max_attempts=settings.openai_max_attempts,
    )


def get_optional_llm_client() -> LLMClient | None:
    """FastAPI dependency for endpoints that work without the LLM (matching scores are computed
    in code; only the explanation needs a model). None when OPENAI_API_KEY is not set."""
    try:
        return get_llm_client()
    except LLMError:
        return None
