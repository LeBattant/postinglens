"""ORM models. Every change here needs a migration: `make migration m="describe the change"`."""

import enum
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, CreatedAt, UUIDPrimaryKey

# Must match the embedding model's output size (text-embedding-3-small = 1536).
# Changing the model to one with another size needs a migration and a re-embed.
EMBEDDING_DIM = 1536


def _str_enum(enum_cls: type[enum.StrEnum], name: str) -> Enum:
    """Store enums as VARCHAR + CHECK instead of a native Postgres ENUM.

    Adding a value is then a one-line migration, not an `ALTER TYPE` dance.
    """
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=32,
        values_callable=lambda e: [m.value for m in e],
    )


class PostingSource(enum.StrEnum):
    TEXT = "text"
    UPLOAD = "upload"


class ExtractionStatus(enum.StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class LLMCallPurpose(enum.StrEnum):
    EXTRACT = "extract"
    EXPLAIN = "explain"
    JUDGE = "judge"
    EMBED = "embed"
    PROFILE = "profile"


class LLMCallStatus(enum.StrEnum):
    OK = "ok"
    ERROR = "error"


class User(UUIDPrimaryKey, CreatedAt, Base):
    __tablename__ = "users"

    name: Mapped[str] = mapped_column(String(200))

    api_keys: Mapped[list["ApiKey"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )


class ApiKey(UUIDPrimaryKey, CreatedAt, Base):
    """Only the SHA-256 of the key is stored; the plain key is shown once, at creation."""

    __tablename__ = "api_keys"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100))
    # First characters of the key (e.g. "pl_3fA9"), so a user can tell their keys apart.
    key_prefix: Mapped[str] = mapped_column(String(16))
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Token bucket for rate limiting (app/core/rate_limit.py). Null means a full bucket, so new
    # and existing keys need no value. Kept in Postgres, not in memory: on Lambda every container
    # would otherwise have its own bucket (ADR-015).
    rate_tokens: Mapped[float | None] = mapped_column(Float)
    rate_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped[User] = relationship(back_populates="api_keys")


class Profile(UUIDPrimaryKey, CreatedAt, Base):
    __tablename__ = "profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    # Structured profile (validated by a Pydantic model before it is stored).
    data: Mapped[dict[str, Any]] = mapped_column(JSONB)
    # Original free text, when the profile was created from text rather than JSON.
    raw_text: Mapped[str | None] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.clock_timestamp(),
        onupdate=func.clock_timestamp(),
    )


class Posting(UUIDPrimaryKey, CreatedAt, Base):
    __tablename__ = "postings"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    source: Mapped[PostingSource] = mapped_column(_str_enum(PostingSource, "posting_source"))
    raw_text: Mapped[str] = mapped_column(Text)
    # Set only for uploads. The storage key is generated, never taken from the file name.
    original_filename: Mapped[str | None] = mapped_column(String(255))
    content_type: Mapped[str | None] = mapped_column(String(100))
    storage_key: Mapped[str | None] = mapped_column(String(512))

    extractions: Mapped[list["Extraction"]] = relationship(
        back_populates="posting", cascade="all, delete-orphan", passive_deletes=True
    )
    chunks: Mapped[list["Chunk"]] = relationship(
        back_populates="posting", cascade="all, delete-orphan", passive_deletes=True
    )


class Extraction(UUIDPrimaryKey, CreatedAt, Base):
    """One extraction attempt. A posting can have several (re-runs, other prompts or models)."""

    __tablename__ = "extractions"
    __table_args__ = (Index("ix_extractions_posting_id_created_at", "posting_id", "created_at"),)

    posting_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("postings.id", ondelete="CASCADE"))
    status: Mapped[ExtractionStatus] = mapped_column(
        _str_enum(ExtractionStatus, "extraction_status")
    )
    # The validated structured requirements; null when the extraction failed.
    data: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    error: Mapped[str | None] = mapped_column(Text)
    prompt_version: Mapped[str] = mapped_column(String(50))
    model: Mapped[str] = mapped_column(String(100))

    posting: Mapped[Posting] = relationship(back_populates="extractions")


class Chunk(UUIDPrimaryKey, CreatedAt, Base):
    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint("posting_id", "chunk_index"),
        # HNSW over cosine distance; see docs/decisions.md (ADR-004).
        Index(
            "ix_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    # No separate index: the unique constraint above starts with posting_id and covers it.
    posting_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("postings.id", ondelete="CASCADE"))
    chunk_index: Mapped[int] = mapped_column(Integer)
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM))
    embedding_model: Mapped[str] = mapped_column(String(100))

    posting: Mapped[Posting] = relationship(back_populates="chunks")


class SkillAlias(UUIDPrimaryKey, Base):
    """Global synonym table, e.g. "postgres" -> "PostgreSQL". Aliases are stored lowercase."""

    __tablename__ = "skill_aliases"

    alias: Mapped[str] = mapped_column(String(100), unique=True)
    canonical: Mapped[str] = mapped_column(String(100), index=True)


class LLMCall(UUIDPrimaryKey, CreatedAt, Base):
    """One row per LLM or embedding API call, for cost and latency queries."""

    __tablename__ = "llm_calls"
    __table_args__ = (Index("ix_llm_calls_created_at", "created_at"),)

    # Nullable: eval runs are not tied to a user. SET NULL keeps the cost history.
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    request_id: Mapped[str | None] = mapped_column(String(64))
    purpose: Mapped[LLMCallPurpose] = mapped_column(_str_enum(LLMCallPurpose, "llm_call_purpose"))
    status: Mapped[LLMCallStatus] = mapped_column(_str_enum(LLMCallStatus, "llm_call_status"))
    model: Mapped[str] = mapped_column(String(100))
    prompt_version: Mapped[str | None] = mapped_column(String(50))
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer)
    cost_usd: Mapped[Decimal] = mapped_column(Numeric(12, 6), default=Decimal(0))
    error: Mapped[str | None] = mapped_column(Text)


class Match(UUIDPrimaryKey, CreatedAt, Base):
    """A posting scored against a profile, with the LLM's explanation. Kept for history and so the
    LLM-as-judge (step 2.6) has real explanations to grade."""

    __tablename__ = "matches"
    __table_args__ = (Index("ix_matches_posting_id_created_at", "posting_id", "created_at"),)

    posting_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("postings.id", ondelete="CASCADE"))
    profile_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True
    )
    # The extraction whose requirements were scored: later extractions do not change this match.
    extraction_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("extractions.id", ondelete="CASCADE"), index=True
    )
    overall: Mapped[int] = mapped_column(Integer)
    scores: Mapped[dict[str, Any]] = mapped_column(JSONB)  # app/services/matching.MatchScores
    explanation: Mapped[str | None] = mapped_column(Text)
    # Why there is no explanation, in our own words (never the provider's message).
    explanation_error: Mapped[str | None] = mapped_column(Text)
    prompt_version: Mapped[str | None] = mapped_column(String(50))
    model: Mapped[str | None] = mapped_column(String(100))
