import json
import logging
from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient

from app.core.logging import JsonFormatter
from app.core.middleware import REQUEST_ID_HEADER, RequestContextMiddleware


class _ListHandler(logging.Handler):
    """Collects formatted JSON lines so tests can assert on what would reach CloudWatch."""

    def __init__(self) -> None:
        super().__init__()
        self.setFormatter(JsonFormatter())
        self.lines: list[dict[str, object]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.append(json.loads(self.format(record)))


@pytest.fixture
def logs() -> Iterator[_ListHandler]:
    handler = _ListHandler()
    root = logging.getLogger()
    old_level = root.level
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    yield handler
    root.removeHandler(handler)
    root.setLevel(old_level)


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.add_middleware(RequestContextMiddleware)

    @app.get("/sync")
    def sync_endpoint() -> dict[str, str]:
        # Sync endpoints run in a thread pool: the request ID must still be visible here.
        logging.getLogger("test.endpoint").info("inside sync endpoint")
        return {"ok": "yes"}

    @app.get("/async")
    async def async_endpoint() -> dict[str, str]:
        logging.getLogger("test.endpoint").info("inside async endpoint")
        return {"ok": "yes"}

    @app.get("/boom")
    def boom() -> None:
        raise RuntimeError("unhandled")

    return TestClient(app, raise_server_exceptions=False)


def _lines_from(handler: _ListHandler, logger: str) -> list[dict[str, object]]:
    return [line for line in handler.lines if line["logger"] == logger]


def _access_lines(handler: _ListHandler) -> list[dict[str, object]]:
    return [line for line in _lines_from(handler, "app.request") if line["message"] == "request"]


def test_generates_request_id_and_returns_it(client: TestClient) -> None:
    response = client.get("/sync")

    request_id = response.headers[REQUEST_ID_HEADER]
    assert len(request_id) == 32  # uuid4 hex


def test_reuses_a_valid_incoming_request_id(client: TestClient) -> None:
    response = client.get("/sync", headers={REQUEST_ID_HEADER: "from-gateway.123"})

    assert response.headers[REQUEST_ID_HEADER] == "from-gateway.123"


@pytest.mark.parametrize("bad", ["has space", "x" * 65, "line\tbreak", "<script>"])
def test_replaces_an_unsafe_incoming_request_id(client: TestClient, bad: str) -> None:
    response = client.get("/sync", headers={REQUEST_ID_HEADER: bad})

    assert response.headers[REQUEST_ID_HEADER] != bad
    assert len(response.headers[REQUEST_ID_HEADER]) == 32


@pytest.mark.parametrize("path", ["/sync", "/async"])
def test_every_log_line_in_a_request_carries_its_id(
    client: TestClient, logs: _ListHandler, path: str
) -> None:
    response = client.get(path)
    request_id = response.headers[REQUEST_ID_HEADER]

    (endpoint_line,) = _lines_from(logs, "test.endpoint")
    (access_line,) = _access_lines(logs)
    assert endpoint_line["request_id"] == request_id
    assert access_line["request_id"] == request_id


def test_access_line_has_method_path_status_and_duration(
    client: TestClient, logs: _ListHandler
) -> None:
    client.get("/sync?secret=do-not-log")

    (line,) = _access_lines(logs)
    assert line["method"] == "GET"
    assert line["path"] == "/sync"  # no query string
    assert line["status_code"] == 200
    assert isinstance(line["duration_ms"], float)


def test_unhandled_error_is_logged_with_traceback_and_as_500(
    client: TestClient, logs: _ListHandler
) -> None:
    response = client.get("/boom")

    assert response.status_code == 500
    request_id = response.headers[REQUEST_ID_HEADER]
    (error_line,) = [line for line in logs.lines if line["message"] == "unhandled error"]
    assert "RuntimeError: unhandled" in str(error_line["exc_info"])
    assert error_line["request_id"] == request_id
    (access_line,) = _access_lines(logs)
    assert access_line["status_code"] == 500
    assert access_line["request_id"] == request_id


def test_error_after_response_started_is_reraised(logs: _ListHandler) -> None:
    app = FastAPI()
    app.add_middleware(RequestContextMiddleware)

    def chunks() -> Iterator[bytes]:
        yield b"first chunk"
        raise RuntimeError("mid-stream")

    @app.get("/stream")
    def stream() -> StreamingResponse:
        return StreamingResponse(chunks())

    # Headers are already sent, so no 500 body can follow: the error must reach the server.
    with pytest.raises(RuntimeError, match="mid-stream"):
        TestClient(app).get("/stream")
    (access_line,) = _access_lines(logs)
    assert access_line["status_code"] == 200  # what the client had already received


def test_lifespan_events_pass_through_untouched(logs: _ListHandler) -> None:
    started: list[bool] = []
    app = FastAPI(on_startup=[lambda: started.append(True)])
    app.add_middleware(RequestContextMiddleware)

    with TestClient(app):  # entering the context runs the ASGI lifespan protocol
        pass

    assert started == [True]
    assert _access_lines(logs) == []  # lifespan is not a request


def test_ids_do_not_leak_between_requests(client: TestClient, logs: _ListHandler) -> None:
    first = client.get("/sync").headers[REQUEST_ID_HEADER]
    second = client.get("/sync").headers[REQUEST_ID_HEADER]

    assert first != second
    assert [line["request_id"] for line in _access_lines(logs)] == [first, second]
