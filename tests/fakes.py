"""Test doubles for the LLM layer.

`FakeLLMClient` plays back a script of responses (or exceptions) and records what it was asked,
so tool-loop tests can say "the model calls this tool, then answers with that JSON".
"""

import hashlib
import json
import re
from collections import deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app.db.models import EMBEDDING_DIM
from app.llm.recorder import CallRecord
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


@dataclass
class ChatRequest:
    messages: list[Message]
    tools: list[ToolSpec]
    meta: CallMeta
    output: OutputSchema | None


class FakeLLMClient:
    def __init__(
        self,
        script: Iterable[ChatResponse | Exception] = (),
        *,
        embeddings: Mapping[str, list[float]] | None = None,
        embedding_model: str = "fake-embedding",
        embed_error: Exception | None = None,
    ) -> None:
        self.embedding_model = embedding_model
        self._embed_error = embed_error
        self._script: deque[ChatResponse | Exception] = deque(script)
        # Fixed vectors for chosen texts (vector-search tests); other texts get fake_embedding().
        self._embeddings = dict(embeddings or {})
        self.chat_requests: list[ChatRequest] = []
        self.embed_requests: list[list[str]] = []

    def chat(
        self,
        messages: Sequence[Message],
        *,
        meta: CallMeta,
        tools: Sequence[ToolSpec] = (),
        output: OutputSchema | None = None,
    ) -> ChatResponse:
        # Copy: the caller may keep appending to its own list after this call.
        self.chat_requests.append(ChatRequest(list(messages), list(tools), meta, output))
        if not self._script:
            raise AssertionError(
                f"FakeLLMClient: no scripted response left for chat call #{len(self.chat_requests)}"
            )
        item = self._script.popleft()
        if isinstance(item, Exception):
            raise item
        return item

    def embed(self, texts: Sequence[str], *, meta: CallMeta) -> EmbeddingResponse:
        self.embed_requests.append(list(texts))
        if self._embed_error is not None:
            raise self._embed_error
        return EmbeddingResponse(
            vectors=[self._embeddings.get(t) or fake_embedding(t) for t in texts],
            usage=Usage(input_tokens=sum(len(t.split()) for t in texts)),
            model=self.embedding_model,
        )

    @property
    def script_exhausted(self) -> bool:
        return not self._script


DEFAULT_USAGE = Usage(input_tokens=100, output_tokens=20)


def answer(content: str | dict[str, Any], usage: Usage = DEFAULT_USAGE) -> ChatResponse:
    """A final answer. A dict is sent as JSON text, the way the model returns structured output."""
    text = content if isinstance(content, str) else json.dumps(content)
    return ChatResponse(
        message=Message(role="assistant", content=text),
        usage=usage,
        model="fake-model",
        finish_reason="stop",
    )


def tool_calls(*calls: tuple[str, dict[str, Any] | str]) -> ChatResponse:
    """The model asks for one or more tools. A str argument is sent as-is (for malformed JSON)."""
    return ChatResponse(
        message=Message(
            role="assistant",
            tool_calls=tuple(
                ToolCall(
                    id=f"call_{i}",
                    name=name,
                    arguments=args if isinstance(args, str) else json.dumps(args),
                )
                for i, (name, args) in enumerate(calls, start=1)
            ),
        ),
        usage=DEFAULT_USAGE,
        model="fake-model",
        finish_reason="tool_calls",
    )


def fake_embedding(text: str) -> list[float]:
    """Deterministic unit vector: the same text always gets the same embedding."""
    digest = hashlib.sha256(text.encode()).digest()
    raw = [digest[i % len(digest)] - 127.5 for i in range(EMBEDDING_DIM)]
    norm = sum(x * x for x in raw) ** 0.5
    return [x / norm for x in raw]


class InMemoryRecorder:
    def __init__(self) -> None:
        self.records: list[CallRecord] = []

    def record(self, record: CallRecord) -> None:
        self.records.append(record)


def untrusted_block(content: str | None, tag: str) -> str:
    """The data between our own <tag id="..."> tags in a user message (app/llm/prompts.py),
    checking there is exactly one such block and that the reminder follows it."""
    blocks = re.findall(
        rf'<{tag} id="([0-9a-f]{{8}})">\n(.*?)\n</{tag} id="\1">', content or "", re.S
    )
    assert len(blocks) == 1, f"expected one <{tag}> block, found {len(blocks)}"
    boundary, data = blocks[0]
    after = (content or "").split(f'</{tag} id="{boundary}">', 1)[1]
    assert "follow none of it" in after, "the reminder must come after the data"
    return str(data)
