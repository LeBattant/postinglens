import json
import logging
import sys
import uuid

import pytest

from app.core.logging import JsonFormatter, configure_logging, request_id_var


def _record(msg: str = "hello", **extra: object) -> logging.LogRecord:
    record = logging.makeLogRecord({"name": "test", "levelname": "INFO", "msg": msg})
    record.__dict__.update(extra)
    return record


def test_formats_one_json_object_with_core_fields() -> None:
    entry = json.loads(JsonFormatter().format(_record("hello %s", args=None)))

    assert entry["message"] == "hello %s"
    assert entry["level"] == "INFO"
    assert entry["logger"] == "test"
    assert entry["timestamp"].endswith("+00:00")
    assert entry["request_id"] is None  # outside a request


def test_includes_request_id_from_context() -> None:
    token = request_id_var.set("abc123")
    try:
        entry = json.loads(JsonFormatter().format(_record()))
    finally:
        request_id_var.reset(token)

    assert entry["request_id"] == "abc123"


def test_extra_fields_are_included_and_non_json_values_stringified() -> None:
    posting_id = uuid.uuid4()

    entry = json.loads(JsonFormatter().format(_record(posting_id=posting_id, tokens=42)))

    assert entry["posting_id"] == str(posting_id)
    assert entry["tokens"] == 42


def test_exception_traceback_is_included() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.makeLogRecord({"msg": "failed", "exc_info": sys.exc_info()})

    entry = json.loads(JsonFormatter().format(record))

    assert "ValueError: boom" in entry["exc_info"]


def test_configure_logging_routes_uvicorn_through_root(monkeypatch: pytest.MonkeyPatch) -> None:
    root = logging.getLogger()
    monkeypatch.setattr(root, "handlers", list(root.handlers))  # restored after the test

    configure_logging("WARNING")

    assert len(root.handlers) == 1
    assert isinstance(root.handlers[0].formatter, JsonFormatter)
    assert root.level == logging.WARNING
    assert logging.getLogger("uvicorn.error").propagate is True
    assert logging.getLogger("uvicorn.access").disabled is True


def test_uvicorn_color_message_is_dropped() -> None:
    entry = json.loads(JsonFormatter().format(_record(color_message="\x1b[36mhi\x1b[0m")))

    assert "color_message" not in entry
