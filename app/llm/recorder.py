"""Writes one llm_calls row per API attempt, for cost and latency queries.

Rows are written in their own session and transaction: a request that fails and rolls back still
spent tokens, and that cost must not disappear with it.
"""

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol

from sqlalchemy.orm import Session, sessionmaker

from app.db.models import LLMCall, LLMCallStatus
from app.llm.types import CallMeta, Usage

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class CallRecord:
    meta: CallMeta
    model: str
    status: LLMCallStatus
    usage: Usage
    latency_ms: int
    cost_usd: Decimal
    request_id: str | None
    error: str | None = None


class CallRecorder(Protocol):
    def record(self, record: CallRecord) -> None: ...


class DbCallRecorder:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def record(self, record: CallRecord) -> None:
        try:
            with self._session_factory() as session:
                session.add(
                    LLMCall(
                        user_id=record.meta.user_id,
                        request_id=record.request_id,
                        purpose=record.meta.purpose,
                        prompt_version=record.meta.prompt_version,
                        status=record.status,
                        model=record.model,
                        input_tokens=record.usage.input_tokens,
                        output_tokens=record.usage.output_tokens,
                        latency_ms=record.latency_ms,
                        cost_usd=record.cost_usd,
                        error=record.error,
                    )
                )
                session.commit()
        except Exception:
            # Bookkeeping must never break the call it describes. The log line still has
            # every figure, so nothing is lost for good.
            logger.exception("could not record llm call")
