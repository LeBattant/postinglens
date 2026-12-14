"""OpenAIClient against a fake HTTP server (httpx.MockTransport).

This runs the real OpenAI SDK end to end (request building, response parsing, its error types)
without the network or an API key, so these tests check our code against the SDK as installed.
"""

import json
import logging
from collections import deque
from collections.abc import Callable
from decimal import Decimal
from typing import Any

import httpx
import openai
import pytest

from app.core.logging import JsonFormatter, request_id_var
from app.db.models import EMBEDDING_DIM, LLMCallPurpose, LLMCallStatus
from app.llm.client import OpenAIClient, get_llm_client
from app.llm.errors import LLMError
from app.llm.types import CallMeta, Message, OutputSchema, ToolCall, ToolSpec, Usage
from tests.fakes import InMemoryRecorder

META = CallMeta(purpose=LLMCallPurpose.EXTRACT, prompt_version="extract_v1")

Reply = httpx.Response | Exception


class FakeOpenAI:
    """Scripted HTTP replies; keeps every request so tests can inspect what was sent."""

    def __init__(self, *replies: Reply) -> None:
        self.replies: deque[Reply] = deque(replies)
        self.requests: list[dict[str, Any]] = []
        self.sleeps: list[float] = []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(json.loads(request.content))
        reply = self.replies.popleft()
        if isinstance(reply, Exception):
            raise reply
        return reply

    def client(self, recorder: InMemoryRecorder, **kwargs: Any) -> OpenAIClient:
        sdk = openai.OpenAI(
            api_key="sk-test",
            base_url="https://api.test/v1",
            max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(self.handler)),
        )
        options: dict[str, Any] = {
            "chat_model": "gpt-5.4-mini",
            "embedding_model": "text-embedding-3-small",
            "reasoning_effort": "low",
            "max_attempts": 4,
        }
        options.update(kwargs)
        return OpenAIClient(client=sdk, recorder=recorder, sleep=self.sleeps.append, **options)


def completion(
    content: str | None = "Hello",
    *,
    tool_calls: list[tuple[str, str, str]] | None = None,  # (call id, name, arguments)
    reasoning: bool = False,
    prompt_tokens: int = 100,
    completion_tokens: int = 20,
    cached_tokens: int = 0,
    status: str = "completed",
    incomplete_reason: str | None = None,
    refusal: bool = False,
) -> httpx.Response:
    """A Responses API reply, with its output items in the order the API sends them."""
    output: list[dict[str, Any]] = []
    if reasoning:
        output.append(
            {"type": "reasoning", "id": "rs_1", "summary": [], "encrypted_content": "opaque"}
        )
    for call_id, name, arguments in tool_calls or ():
        output.append(
            {
                "type": "function_call",
                "id": f"fc_{call_id}",
                "call_id": call_id,
                "name": name,
                "arguments": arguments,
                "status": "completed",
            }
        )
    if content is not None or refusal:
        part = (
            {"type": "refusal", "refusal": "I can't help with that."}
            if refusal
            else {"type": "output_text", "text": content, "annotations": []}
        )
        output.append(
            {
                "type": "message",
                "id": "msg_1",
                "role": "assistant",
                "status": "completed",
                "content": [part],
            }
        )
    return httpx.Response(
        200,
        json={
            "id": "resp_1",
            "object": "response",
            "created_at": 0,
            "model": "gpt-5.4-mini",
            "status": status,
            "incomplete_details": {"reason": incomplete_reason} if incomplete_reason else None,
            "output": output,
            "parallel_tool_calls": True,
            "tool_choice": "auto",
            "tools": [],
            "usage": {
                "input_tokens": prompt_tokens,
                "input_tokens_details": {"cached_tokens": cached_tokens},
                "output_tokens": completion_tokens,
                "output_tokens_details": {"reasoning_tokens": 0},
                "total_tokens": prompt_tokens + completion_tokens,
            },
        },
    )


def error(
    status: int, message: str = "boom", headers: dict[str, str] | None = None
) -> httpx.Response:
    return httpx.Response(
        status, json={"error": {"message": message, "type": "x", "code": None}}, headers=headers
    )


def embeddings(*vectors: list[float], tokens: int = 5) -> httpx.Response:
    data = [{"object": "embedding", "index": i, "embedding": v} for i, v in enumerate(vectors)]
    data.reverse()  # the API does not promise order; the client must sort by index
    return httpx.Response(
        200,
        json={
            "object": "list",
            "data": data,
            "model": "text-embedding-3-small",
            "usage": {"prompt_tokens": tokens, "total_tokens": tokens},
        },
    )


@pytest.fixture
def recorder() -> InMemoryRecorder:
    return InMemoryRecorder()


def _chat(client: OpenAIClient, **kwargs: Any) -> Any:
    return client.chat(
        [Message.system("You extract."), Message.user("Posting")], meta=META, **kwargs
    )


# --- chat ----------------------------------------------------------------------------------


def test_chat_returns_text_usage_and_model(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(completion("Hello", prompt_tokens=100, completion_tokens=20, cached_tokens=40))

    response = _chat(api.client(recorder))

    assert response.message == Message(role="assistant", content="Hello")
    assert response.usage == Usage(input_tokens=100, output_tokens=20, cached_input_tokens=40)
    assert response.model == "gpt-5.4-mini"
    assert response.finish_reason == "stop"


def test_chat_request_is_a_stateless_responses_call(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(completion())

    _chat(api.client(recorder))

    (sent,) = api.requests
    assert sent["model"] == "gpt-5.4-mini"
    assert sent["input"] == [
        {"role": "system", "content": "You extract."},
        {"role": "user", "content": "Posting"},
    ]
    assert sent["reasoning"] == {"effort": "low"}
    # Nothing is kept on OpenAI's side; the reasoning comes back encrypted instead (ADR-029).
    assert sent["store"] is False
    assert sent["include"] == ["reasoning.encrypted_content"]
    assert "tools" not in sent  # omitted entirely when there are none


def test_reasoning_effort_can_be_left_out(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(completion())

    _chat(api.client(recorder, reasoning_effort=None))

    assert "reasoning" not in api.requests[0]
    assert "include" not in api.requests[0]


def test_tools_and_a_tool_round_trip_are_sent_in_openai_format(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(completion())
    tool = ToolSpec(
        name="lookup_skill_alias",
        description="Normalize a skill name.",
        parameters={"type": "object", "properties": {"name": {"type": "string"}}},
    )
    history = [
        Message.user("Posting"),
        Message(
            role="assistant",
            tool_calls=(ToolCall("call_1", "lookup_skill_alias", '{"name":"pg"}'),),
        ),
        Message.tool_result("call_1", '{"canonical":"PostgreSQL"}'),
    ]

    api.client(recorder).chat(history, meta=META, tools=[tool])

    sent = api.requests[0]
    assert sent["tools"] == [
        {
            "type": "function",
            "name": "lookup_skill_alias",
            "description": "Normalize a skill name.",
            "parameters": {"type": "object", "properties": {"name": {"type": "string"}}},
            "strict": True,
        }
    ]
    assert sent["input"][1] == {
        "type": "function_call",
        "call_id": "call_1",
        "name": "lookup_skill_alias",
        "arguments": '{"name":"pg"}',
    }
    assert sent["input"][2] == {
        "type": "function_call_output",
        "call_id": "call_1",
        "output": '{"canonical":"PostgreSQL"}',
    }


def test_tool_calls_in_the_response_are_parsed(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(
        completion(None, tool_calls=[("call_9", "lookup_skill_alias", '{"name": "k8s"}')])
    )

    response = _chat(api.client(recorder))

    assert response.message.content is None
    assert response.message.tool_calls == (
        ToolCall(id="call_9", name="lookup_skill_alias", arguments='{"name": "k8s"}'),
    )
    assert response.finish_reason == "tool_calls"


def test_the_models_own_items_go_back_unchanged_next_turn(recorder: InMemoryRecorder) -> None:
    # A tool loop: the first answer (reasoning + a tool call) is part of the second request,
    # reasoning included, exactly as the API sent it.
    api = FakeOpenAI(
        completion(None, reasoning=True, tool_calls=[("call_1", "lookup", "{}")]),
        completion("done"),
    )
    client = api.client(recorder)
    history = [Message.user("Posting")]

    first = client.chat(history, meta=META)
    client.chat([*history, first.message, Message.tool_result("call_1", "[]")], meta=META)

    sent = api.requests[1]["input"]
    assert sent[1] == {
        "type": "reasoning",
        "id": "rs_1",
        "summary": [],
        "encrypted_content": "opaque",
    }
    assert sent[2]["type"] == "function_call"
    assert (sent[2]["call_id"], sent[2]["id"]) == ("call_1", "fc_call_1")
    assert sent[3] == {"type": "function_call_output", "call_id": "call_1", "output": "[]"}


def test_a_refusal_is_an_empty_answer(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(completion(None, refusal=True))

    response = _chat(api.client(recorder))

    assert response.message.content is None
    assert response.finish_reason == "stop"


def test_a_cut_off_answer_reports_length(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(
        completion('{"title": ', status="incomplete", incomplete_reason="max_output_tokens")
    )

    response = _chat(api.client(recorder))

    assert response.message.content == '{"title": '
    assert response.finish_reason == "length"


# --- recording -----------------------------------------------------------------------------


def test_each_call_is_recorded_with_cost_and_request_id(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(completion(prompt_tokens=100, completion_tokens=20, cached_tokens=40))
    token = request_id_var.set("req-123")
    try:
        _chat(api.client(recorder))
    finally:
        request_id_var.reset(token)

    (record,) = recorder.records
    assert record.status == LLMCallStatus.OK
    assert record.meta == META
    assert record.model == "gpt-5.4-mini"
    assert record.request_id == "req-123"
    assert record.error is None
    assert record.latency_ms >= 0
    # 60 uncached x $0.75 + 40 cached x $0.075 + 20 output x $4.50, per 1M tokens
    assert record.cost_usd == Decimal("0.000138")


def _llm_call_lines(caplog: pytest.LogCaptureFixture) -> list[dict[str, Any]]:
    """The "llm call" log lines exactly as CloudWatch receives them (JSON, ADR-005)."""
    formatter = JsonFormatter()
    lines = [json.loads(formatter.format(r)) for r in caplog.records]
    return [line for line in lines if line["message"] == "llm call"]


def test_llm_call_log_line_has_the_fields_cloudwatch_metrics_read(
    recorder: InMemoryRecorder, caplog: pytest.LogCaptureFixture
) -> None:
    # The metric filters in infra/cloudwatch/ (ADR-025) read these fields by name. They must be
    # JSON numbers: a filter that reads a string publishes nothing, without any error.
    api = FakeOpenAI(completion(prompt_tokens=100, completion_tokens=20), error(400, "nope"))
    client = api.client(recorder)
    with caplog.at_level(logging.INFO, logger="app.llm.client"):
        _chat(client)
        with pytest.raises(LLMError):
            _chat(client)

    ok, failed = _llm_call_lines(caplog)
    assert ok["purpose"] == "extract"
    assert ok["status"] == "ok"
    assert (ok["input_tokens"], ok["output_tokens"]) == (100, 20)
    assert isinstance(ok["latency_ms"], int)
    assert failed["status"] == "error"
    assert isinstance(failed["latency_ms"], int)


# --- retries -------------------------------------------------------------------------------


def test_rate_limit_is_retried_after_retry_after(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(error(429, "Rate limit reached", {"retry-after": "2"}), completion("ok"))

    response = _chat(api.client(recorder))

    assert response.message.content == "ok"
    assert api.sleeps == [2.0]
    assert [r.status for r in recorder.records] == [LLMCallStatus.ERROR, LLMCallStatus.OK]
    assert recorder.records[0].error == "RateLimitError (429): Rate limit reached"


@pytest.mark.parametrize(
    "first_failure",
    [error(500), error(503), httpx.ReadTimeout("slow"), httpx.ConnectError("refused")],
    ids=["500", "503", "timeout", "connection"],
)
def test_transient_failures_are_retried_with_backoff(
    recorder: InMemoryRecorder, first_failure: Reply
) -> None:
    api = FakeOpenAI(first_failure, completion("ok"))

    response = _chat(api.client(recorder))

    assert response.message.content == "ok"
    (wait,) = api.sleeps
    assert 0 < wait <= 20


def test_gives_up_after_max_attempts(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(*(error(500) for _ in range(3)))

    with pytest.raises(LLMError) as exc_info:
        _chat(api.client(recorder, max_attempts=3))

    assert exc_info.value.status == 502
    assert isinstance(exc_info.value.__cause__, openai.InternalServerError)
    assert len(api.requests) == 3
    assert len(api.sleeps) == 2  # no wait after the last attempt
    assert all(r.status == LLMCallStatus.ERROR for r in recorder.records)


@pytest.mark.parametrize("status", [400, 401, 404])
def test_client_errors_are_not_retried(recorder: InMemoryRecorder, status: int) -> None:
    api = FakeOpenAI(error(status, "nope"))

    with pytest.raises(LLMError):
        _chat(api.client(recorder))

    assert len(api.requests) == 1
    assert api.sleeps == []


def test_llm_error_detail_does_not_leak_provider_message(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(error(401, "Incorrect API key provided: sk-abc***xyz"))

    with pytest.raises(LLMError) as exc_info:
        _chat(api.client(recorder))

    assert "sk-" not in str(exc_info.value.detail)


# --- embeddings ----------------------------------------------------------------------------


def _vector(value: float) -> list[float]:
    return [value] * EMBEDDING_DIM


def test_embed_returns_vectors_in_input_order(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(embeddings(_vector(0.1), _vector(0.2), tokens=7))

    response = api.client(recorder).embed(["first", "second"], meta=META)

    assert [v[0] for v in response.vectors] == [0.1, 0.2]
    assert response.usage == Usage(input_tokens=7)
    sent = api.requests[0]
    assert (sent["model"], sent["input"]) == ("text-embedding-3-small", ["first", "second"])
    assert sent["dimensions"] == EMBEDDING_DIM
    (record,) = recorder.records
    assert record.cost_usd == Decimal("0.000000")  # 7 tokens x $0.02 / 1M rounds to 0


def test_embed_with_no_texts_makes_no_request(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI()

    assert api.client(recorder).embed([], meta=META).vectors == []
    assert api.requests == []


@pytest.mark.parametrize(
    ("texts", "reply"),
    [
        (["a"], embeddings([0.1, 0.2, 0.3])),  # wrong dimension
        (["a", "b"], embeddings(_vector(0.1))),  # one vector for two texts
    ],
    ids=["wrong-dimension", "missing-vector"],
)
def test_embed_rejects_unexpected_shapes(
    recorder: InMemoryRecorder, texts: list[str], reply: httpx.Response
) -> None:
    api = FakeOpenAI(reply)

    with pytest.raises(LLMError, match="unexpected result"):
        api.client(recorder).embed(texts, meta=META)


def test_non_json_error_body_is_not_stored(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(httpx.Response(400, text="<html>proxy error page</html>"))

    with pytest.raises(LLMError):
        _chat(api.client(recorder))

    assert recorder.records[0].error == "BadRequestError (400): Error code: 400"


# --- configuration -------------------------------------------------------------------------


def test_missing_api_key_fails_with_a_clear_502(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import Settings

    monkeypatch.setattr(
        "app.llm.client.get_settings",
        lambda: Settings(_env_file=None, openai_api_key=None),  # type: ignore[call-arg]
    )

    with pytest.raises(LLMError, match="not configured"):
        get_llm_client.__wrapped__()


def test_client_is_built_from_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import Settings

    settings = Settings(_env_file=None, openai_api_key="sk-test", openai_chat_model="gpt-5-nano")  # type: ignore[call-arg]
    monkeypatch.setattr("app.llm.client.get_settings", lambda: settings)

    client: Callable[[], Any] = get_llm_client.__wrapped__
    built = client()

    assert isinstance(built, OpenAIClient)
    assert built.chat_model == "gpt-5-nano"


def test_output_schema_is_sent_as_a_strict_text_format(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(completion('{"title": "x"}'))
    schema = {"type": "object", "properties": {"title": {"type": "string"}}}

    _chat(api.client(recorder), output=OutputSchema(name="posting_requirements", schema=schema))

    assert api.requests[0]["text"] == {
        "format": {
            "type": "json_schema",
            "name": "posting_requirements",
            "schema": schema,
            "strict": True,
        }
    }


def test_no_text_format_without_an_output_schema(recorder: InMemoryRecorder) -> None:
    api = FakeOpenAI(completion())

    _chat(api.client(recorder))

    assert "text" not in api.requests[0]


def test_optional_client_is_none_without_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.core.config import Settings
    from app.llm import client as client_module

    monkeypatch.setattr(
        client_module,
        "get_llm_client",
        lambda: get_llm_client.__wrapped__(),  # uncached, so the patched settings are read
    )
    monkeypatch.setattr(
        "app.llm.client.get_settings",
        lambda: Settings(_env_file=None, openai_api_key=None),  # type: ignore[call-arg]
    )
    assert client_module.get_optional_llm_client() is None

    monkeypatch.setattr(
        "app.llm.client.get_settings",
        lambda: Settings(_env_file=None, openai_api_key="sk-test"),  # type: ignore[call-arg]
    )
    assert isinstance(client_module.get_optional_llm_client(), OpenAIClient)


def test_an_assistant_message_without_provider_items_is_sent_as_text(
    recorder: InMemoryRecorder,
) -> None:
    # A history built by hand or replayed from a recording has no provider items.
    api = FakeOpenAI(completion())
    history = [Message.user("Posting"), Message(role="assistant", content='{"title": 1}')]

    api.client(recorder).chat([*history, Message.user("Fix the errors.")], meta=META)

    assert api.requests[0]["input"][1] == {"role": "assistant", "content": '{"title": 1}'}


def test_a_response_without_usage_counts_zero_tokens(recorder: InMemoryRecorder) -> None:
    reply = completion()
    body = reply.json()
    del body["usage"]
    api = FakeOpenAI(httpx.Response(200, json=body))

    response = _chat(api.client(recorder))

    assert response.usage == Usage()
