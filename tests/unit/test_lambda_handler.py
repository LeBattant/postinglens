"""The Lambda entry point, called with the event a Function URL sends (ADR-022)."""

import json
from typing import Any, cast
from unittest.mock import MagicMock

from mangum.types import LambdaContext

from app.lambda_handler import handler


def _function_url_event(method: str, path: str) -> dict[str, Any]:
    """A Function URL request event (payload format 2.0), trimmed to what Mangum reads."""
    host = "abc123.lambda-url.eu-central-1.on.aws"
    return {
        "version": "2.0",
        "routeKey": "$default",
        "rawPath": path,
        "rawQueryString": "",
        "headers": {"host": host, "x-forwarded-proto": "https", "x-forwarded-port": "443"},
        "requestContext": {
            "accountId": "anonymous",
            "apiId": "abc123",
            "domainName": host,
            "http": {
                "method": method,
                "path": path,
                "protocol": "HTTP/1.1",
                "sourceIp": "203.0.113.1",
                "userAgent": "pytest",
            },
            "requestId": "req-1",
            "routeKey": "$default",
            "stage": "$default",
            "timeEpoch": 1796032800000,
        },
        "isBase64Encoded": False,
    }


def _invoke(method: str, path: str) -> dict[str, Any]:
    return handler(_function_url_event(method, path), cast(LambdaContext, MagicMock()))


def test_health_through_the_lambda_handler() -> None:
    response = _invoke("GET", "/health")

    assert response["statusCode"] == 200
    assert response["isBase64Encoded"] is False
    assert json.loads(response["body"]) == {"status": "ok"}
    assert response["headers"]["x-request-id"]


def test_problem_json_errors_are_returned_as_text_not_base64() -> None:
    response = _invoke("GET", "/no-such-route")

    assert response["statusCode"] == 404
    assert response["headers"]["content-type"] == "application/problem+json"
    assert response["isBase64Encoded"] is False
    assert json.loads(response["body"])["status"] == 404
