from http import HTTPStatus

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.core.errors import (
    PROBLEM_CONTENT_TYPE,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitedError,
    problem_responses,
    register_error_handlers,
)
from app.core.middleware import REQUEST_ID_HEADER, RequestContextMiddleware


@pytest.fixture
def client() -> TestClient:
    app = FastAPI()
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)

    errors = {
        "bad-request": BadRequestError("Bad input."),
        "unauthenticated": AuthenticationError("Invalid API key."),
        "forbidden": PermissionDeniedError("Not allowed."),
        "not-found": NotFoundError("Posting not found."),
    }

    @app.get("/raise/{name}")
    def raise_app_error(name: str) -> None:
        raise errors[name]

    @app.get("/rate-limited")
    def rate_limited() -> None:
        raise RateLimitedError(retry_after_seconds=30)

    @app.get("/http-exception")
    def http_exception() -> None:
        raise HTTPException(status_code=409, detail="Already exists.")

    @app.get("/items")
    def items(limit: int) -> dict[str, int]:
        return {"limit": limit}

    @app.get("/crash")
    def crash() -> None:
        raise RuntimeError("password=hunter2 at db.internal")

    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("name", "status", "title", "detail"),
    [
        ("bad-request", 400, "Bad Request", "Bad input."),
        ("unauthenticated", 401, "Unauthorized", "Invalid API key."),
        ("forbidden", 403, "Forbidden", "Not allowed."),
        ("not-found", 404, "Not Found", "Posting not found."),
    ],
)
def test_app_errors_become_problem_details(
    client: TestClient, name: str, status: int, title: str, detail: str
) -> None:
    response = client.get(f"/raise/{name}")

    assert response.status_code == status
    assert response.headers["content-type"] == PROBLEM_CONTENT_TYPE
    assert response.json() == {
        "type": "about:blank",
        "title": title,
        "status": status,
        "detail": detail,
        "request_id": response.headers[REQUEST_ID_HEADER],
    }


def test_401_tells_the_client_how_to_authenticate(client: TestClient) -> None:
    response = client.get("/raise/unauthenticated")

    assert response.headers["www-authenticate"] == "ApiKey"


def test_429_has_retry_after(client: TestClient) -> None:
    response = client.get("/rate-limited")

    assert response.status_code == 429
    assert response.headers["retry-after"] == "30"
    assert response.json()["title"] == "Too Many Requests"


def test_http_exception_keeps_its_detail(client: TestClient) -> None:
    response = client.get("/http-exception")

    assert response.status_code == 409
    assert response.json()["detail"] == "Already exists."


def test_unknown_route_is_a_404_problem_without_redundant_detail(client: TestClient) -> None:
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.headers["content-type"] == PROBLEM_CONTENT_TYPE
    assert "detail" not in response.json()  # "Not Found" would only repeat the title


def test_wrong_method_is_a_405_problem(client: TestClient) -> None:
    response = client.post("/items")

    assert response.status_code == 405
    assert response.json()["title"] == "Method Not Allowed"


def test_validation_error_lists_fields_without_echoing_input(client: TestClient) -> None:
    response = client.get("/items", params={"limit": "secret-value"})

    assert response.status_code == 422
    body = response.json()
    # Python 3.12 says "Unprocessable Entity"; 3.13+ uses RFC 9110's "Unprocessable Content".
    assert body["title"] == HTTPStatus.UNPROCESSABLE_ENTITY.phrase
    assert body["errors"] == [
        {
            "loc": ["query", "limit"],
            "msg": "Input should be a valid integer, unable to parse string as an integer",
            "type": "int_parsing",
        }
    ]
    assert "secret-value" not in response.text


def test_unhandled_error_is_a_generic_500_with_request_id(client: TestClient) -> None:
    response = client.get("/crash", headers={REQUEST_ID_HEADER: "trace-42"})

    assert response.status_code == 500
    assert response.headers["content-type"] == PROBLEM_CONTENT_TYPE
    assert response.headers[REQUEST_ID_HEADER] == "trace-42"
    assert response.json() == {
        "type": "about:blank",
        "title": "Internal Server Error",
        "status": 500,
        "detail": "An unexpected error occurred.",
        "request_id": "trace-42",
    }
    assert "hunter2" not in response.text


def test_openapi_documents_problem_responses() -> None:
    app = FastAPI()

    @app.get("/thing", responses=problem_responses(401, 404))
    def thing() -> None: ...

    responses = app.openapi()["paths"]["/thing"]["get"]["responses"]

    assert set(responses) >= {"401", "404"}
    assert PROBLEM_CONTENT_TYPE in responses["401"]["content"]
    assert responses["404"]["description"] == "Not Found"
