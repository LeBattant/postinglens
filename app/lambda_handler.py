"""AWS Lambda entry point: the FastAPI app behind a Function URL (ADR-022).

A Function URL sends the same event format as an API Gateway HTTP API (payload 2.0), which
Mangum turns into an ASGI request. The image's CMD names `app.lambda_handler.handler`.
"""

import logging

from mangum import Mangum
from mangum.adapter import DEFAULT_TEXT_MIME_TYPES

from app.main import app

# Mangum logs its own line per request; app.request (ADR-005) already logs each one with more.
logging.getLogger("mangum").setLevel(logging.WARNING)

# The app has no startup or shutdown hooks, and Lambda freezes the process between requests
# instead of shutting it down, so there is nothing for the lifespan protocol to do.
# Error bodies are application/problem+json (ADR-006). Mangum base64-encodes any type it does
# not know as text, which would make them a third larger and unreadable in logs.
handler = Mangum(
    app,
    lifespan="off",
    text_mime_types=[*DEFAULT_TEXT_MIME_TYPES, "application/problem+json"],
)
