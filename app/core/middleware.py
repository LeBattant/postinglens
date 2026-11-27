import logging
import re
import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import problem_response
from app.core.logging import request_id_var

REQUEST_ID_HEADER = "X-Request-ID"

# Accept a caller's request ID only if it is short and plain. Anything else is replaced, so a
# client cannot inject newlines or huge strings into the logs.
_VALID_REQUEST_ID = re.compile(r"[A-Za-z0-9._-]{1,64}")

logger = logging.getLogger("app.request")


class RequestContextMiddleware:
    """Assign a request ID, return it in `X-Request-ID`, and log one line per request.

    It is also the last-resort error handler: an unhandled exception becomes a problem+json 500
    here, while the request ID is still known. (Starlette's own 500 handler runs outside all
    user middleware, after the ID is gone.)

    Written as plain ASGI rather than with Starlette's BaseHTTPMiddleware: it is lighter and
    does not interfere with streaming responses (a stretch goal).
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = _incoming_request_id(scope) or uuid.uuid4().hex
        token = request_id_var.set(request_id)
        start = time.perf_counter()
        status_code = 500  # what the client gets if the app raises before responding
        response_started = False

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                status_code = message["status"]
                response_started = True
                MutableHeaders(scope=message).append(REQUEST_ID_HEADER, request_id)
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        except Exception:
            logger.exception("unhandled error")
            if response_started:
                raise  # too late to send an error response; let the server close the connection
            # Generic on purpose: exception messages can contain SQL, hosts or user data.
            response = problem_response(500, "An unexpected error occurred.")
            await response(scope, receive, send_with_request_id)
        finally:
            logger.info(
                "request",
                extra={
                    "method": scope["method"],
                    # Path only: query strings can carry data that should not be in logs.
                    "path": scope["path"],
                    "status_code": status_code,
                    "duration_ms": round((time.perf_counter() - start) * 1000, 1),
                },
            )
            request_id_var.reset(token)


def _incoming_request_id(scope: Scope) -> str | None:
    for name, value in scope["headers"]:
        if name == b"x-request-id":
            candidate = value.decode("latin-1")
            return candidate if _VALID_REQUEST_ID.fullmatch(candidate) else None
    return None
