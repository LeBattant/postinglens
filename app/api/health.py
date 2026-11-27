import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db

router = APIRouter(tags=["health"])
logger = logging.getLogger(__name__)


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ReadyChecks(BaseModel):
    database: Literal["ok", "error"]


class ReadyResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    checks: ReadyChecks


@router.get("/health")
def health() -> HealthResponse:
    """Liveness probe: the process is up. Does not touch the database (that is `/ready`)."""
    return HealthResponse(status="ok")


@router.get(
    "/ready",
    responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ReadyResponse}},
)
def ready(response: Response, db: Annotated[Session, Depends(get_db)]) -> ReadyResponse:
    """Readiness probe: the API can serve requests, i.e. the database answers."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        # The detail goes to the logs only; the response must not leak hosts or credentials.
        logger.exception("readiness check failed: database unreachable")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadyResponse(status="unavailable", checks=ReadyChecks(database="error"))
    return ReadyResponse(status="ok", checks=ReadyChecks(database="ok"))
