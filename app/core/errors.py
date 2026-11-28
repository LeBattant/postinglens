"""Problem Details (RFC 9457) error responses, used for every error the API returns.

Every error body has the same shape and the `application/problem+json` content type, so
clients handle errors in one place. Each body includes the request ID, which a user can quote
in a bug report and which finds the matching log lines.
"""

from collections.abc import Mapping
from http import HTTPStatus
from types import MappingProxyType
from typing import Any, ClassVar

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import request_id_var

PROBLEM_CONTENT_TYPE = "application/problem+json"


class FieldError(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class Problem(BaseModel):
    """Response body for every error (RFC 9457)."""

    type: str = "about:blank"  # RFC 9457: "about:blank" means "see the status code"
    title: str
    status: int
    detail: str | None = None
    request_id: str | None = None
    errors: list[FieldError] | None = None  # only for 422 validation errors


def problem_responses(*statuses: int) -> dict[int | str, dict[str, Any]]:
    """For routers' `responses=`: documents the real error shape in the OpenAPI schema (and so
    in the generated frontend types) instead of FastAPI's default."""
    return {
        s: {
            "model": Problem,
            "content": {PROBLEM_CONTENT_TYPE: {}},
            "description": HTTPStatus(s).phrase,
        }
        for s in statuses
    }


class AppError(Exception):
    """Base for errors that application code raises on purpose. Subclasses set the status."""

    status: ClassVar[int] = HTTPStatus.BAD_REQUEST
    default_headers: ClassVar[Mapping[str, str]] = MappingProxyType({})

    def __init__(self, detail: str | None = None, *, headers: Mapping[str, str] | None = None):
        super().__init__(detail)
        self.detail = detail
        self.headers = {**self.default_headers, **(headers or {})}


class BadRequestError(AppError):
    status = HTTPStatus.BAD_REQUEST


class AuthenticationError(AppError):
    status = HTTPStatus.UNAUTHORIZED
    default_headers = MappingProxyType({"WWW-Authenticate": "ApiKey"})  # read-only, shared


class PermissionDeniedError(AppError):
    status = HTTPStatus.FORBIDDEN


class NotFoundError(AppError):
    """Also used for resources that exist but belong to another user, so IDs cannot be probed."""

    status = HTTPStatus.NOT_FOUND


class ConflictError(AppError):
    """The request is valid, but the resource is not in a state that allows it (e.g. matching a
    posting that has not been extracted yet)."""

    status = HTTPStatus.CONFLICT


class PayloadTooLargeError(AppError):
    status = HTTPStatus.REQUEST_ENTITY_TOO_LARGE


class UnsupportedMediaTypeError(AppError):
    status = HTTPStatus.UNSUPPORTED_MEDIA_TYPE


class UnprocessableError(AppError):
    """Well-formed input that cannot be used, e.g. a PDF with no extractable text."""

    status = HTTPStatus.UNPROCESSABLE_ENTITY


class RateLimitedError(AppError):
    status = HTTPStatus.TOO_MANY_REQUESTS

    def __init__(self, retry_after_seconds: int, detail: str = "Rate limit exceeded.") -> None:
        super().__init__(detail, headers={"Retry-After": str(retry_after_seconds)})


def problem_response(
    status: int,
    detail: str | None = None,
    *,
    errors: list[FieldError] | None = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = Problem(
        title=HTTPStatus(status).phrase,
        status=status,
        detail=detail,
        request_id=request_id_var.get(),
        errors=errors,
    )
    return JSONResponse(
        body.model_dump(exclude_none=True),
        status_code=status,
        headers=headers,
        media_type=PROBLEM_CONTENT_TYPE,
    )


# Starlette types every handler as (Request, Exception); each one re-checks its own type.


async def _app_error_handler(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):  # pragma: no cover - registered for AppError only
        raise exc
    return problem_response(exc.status, exc.detail, headers=exc.headers)


async def _http_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    # Framework errors: unknown route (404), wrong method (405), and any raised HTTPException.
    if not isinstance(exc, StarletteHTTPException):  # pragma: no cover
        raise exc
    detail = exc.detail if exc.detail != HTTPStatus(exc.status_code).phrase else None
    return problem_response(exc.status_code, detail, headers=exc.headers)


async def _validation_error_handler(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):  # pragma: no cover
        raise exc
    # Deliberately leaves out each error's "input": it echoes what the client sent, which can
    # be a whole posting or a secret pasted into the wrong field.
    errors = [FieldError(loc=list(e["loc"]), msg=e["msg"], type=e["type"]) for e in exc.errors()]
    return problem_response(
        HTTPStatus.UNPROCESSABLE_ENTITY, "The request is invalid.", errors=errors
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_exception_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    # Unhandled exceptions (500) are turned into a problem response by RequestContextMiddleware,
    # which still knows the request ID at that point. See app/core/middleware.py.
