"""JSON logging with a request ID on every line.

One JSON object per line on stdout. Locally that is the terminal; on Lambda it goes straight to
CloudWatch Logs, where Logs Insights can filter on any field (`filter request_id = "..."`).
"""

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

# Set by RequestContextMiddleware for the duration of one request. Contextvars follow the request
# into the thread pool FastAPI uses for sync endpoints, so sync code sees the right ID too.
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Attributes every LogRecord has. Anything else on a record came from `extra={...}`.
# `color_message` is uvicorn's copy of the message with terminal colour codes: noise in JSON.
_SKIPPED_ATTRS = frozenset(logging.makeLogRecord({}).__dict__) | {
    "message",
    "asctime",
    "color_message",
}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        entry.update(
            {k: v for k, v in record.__dict__.items() if k not in _SKIPPED_ATTRS and k not in entry}
        )
        if record.exc_info:
            entry["exc_info"] = self.formatException(record.exc_info)
        # default=str: an odd value in `extra` (UUID, Decimal, ...) must never break logging.
        return json.dumps(entry, default=str)


def configure_logging(level: str) -> None:
    """Send all logs, including uvicorn's, through one JSON handler on stdout."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)

    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers = []
        uvicorn_logger.propagate = True
    # RequestContextMiddleware writes one access line per request (with request ID and
    # duration), so uvicorn's own access log would only duplicate it.
    logging.getLogger("uvicorn.access").disabled = True
