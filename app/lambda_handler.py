"""AWS Lambda entry point: the FastAPI app behind a Function URL (ADR-022).

A Function URL sends the same event format as an API Gateway HTTP API (payload 2.0), which
Mangum turns into an ASGI request. The image's CMD names `app.lambda_handler.handler`.

One more event, `{"action": "migrate"}`, runs the database migrations (ADR-024). Only a direct
invoke can send it: that needs `lambda:InvokeFunction` in IAM (the deploy role has it), while the
public may invoke the function only through its URL, which always sends an HTTP event.
"""

import logging
from typing import Any

from mangum import Mangum
from mangum.adapter import DEFAULT_TEXT_MIME_TYPES
from mangum.types import LambdaContext

from app.core.aws_secrets import load_secret_into_environ

# Before app.main is imported: importing it reads the settings, and on AWS the database URL and
# the OpenAI key come from Secrets Manager (APP_SECRET_ID), not from the environment.
_loaded_from_secret = load_secret_into_environ()

from app.main import app  # noqa: E402

logging.getLogger(__name__).info(
    "settings loaded from secret", extra={"names": _loaded_from_secret}
)

# Mangum logs its own line per request; app.request (ADR-005) already logs each one with more.
logging.getLogger("mangum").setLevel(logging.WARNING)

# The app has no startup or shutdown hooks, and Lambda freezes the process between requests
# instead of shutting it down, so there is nothing for the lifespan protocol to do.
# Error bodies are application/problem+json (ADR-006). Mangum base64-encodes any type it does
# not know as text, which would make them a third larger and unreadable in logs.
http_handler = Mangum(
    app,
    lifespan="off",
    text_mime_types=[*DEFAULT_TEXT_MIME_TYPES, "application/problem+json"],
)

MIGRATE_EVENT = {"action": "migrate"}


def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    if event == MIGRATE_EVENT:
        # Imported here: the HTTP path never needs Alembic.
        from app.db.migrate import upgrade_to_head

        # A failed migration raises, so the invoke reports a FunctionError and the deploy stops.
        return {"status": "ok", "revision": upgrade_to_head()}
    return http_handler(event, context)
