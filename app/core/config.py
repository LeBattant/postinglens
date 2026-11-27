from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables (and `.env` locally)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "PostingLens"
    environment: str = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    # Default matches docker-compose.yml so a fresh clone works without a `.env`.
    # 127.0.0.1 rather than localhost: see the note in .env.example.
    database_url: str = "postgresql+psycopg://postinglens:postinglens@127.0.0.1:5432/postinglens"

    # Where uploaded files go: a local folder in development, an S3 bucket on AWS (ADR-002).
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_dir: Path = Path("var/uploads")
    s3_bucket: str | None = None

    # Uploads larger than this are rejected with 413. API Gateway + Lambda cap request bodies at
    # about 6 MB anyway, so a larger value would never be reached on AWS.
    max_upload_bytes: int = 5 * 1024 * 1024

    # OpenAI. The key is optional so the API starts (and tests run) without one; endpoints that
    # need the LLM fail with 502 until it is set. SecretStr keeps it out of reprs and logs.
    openai_api_key: SecretStr | None = None
    openai_chat_model: str = "gpt-5-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # Reasoning effort for GPT-5-family models; None sends nothing (for models without it).
    # "low" keeps latency down: API Gateway cuts requests off at 30 s (see ADR-008).
    openai_reasoning_effort: Literal["minimal", "low", "medium", "high"] | None = "low"
    # Per attempt. Attempts include the first try, so 4 = up to 3 retries.
    openai_timeout_seconds: float = 25.0
    openai_max_attempts: int = 4

    @field_validator("openai_api_key", "openai_reasoning_effort", "s3_bucket", mode="before")
    @classmethod
    def _empty_means_unset(cls, value: object) -> object:
        # `OPENAI_API_KEY=` in .env arrives as "", not as a missing value. Without this, an empty
        # key would count as configured and fail later with a confusing 401 from OpenAI.
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _s3_needs_a_bucket(self) -> Self:
        if self.storage_backend == "s3" and not self.s3_bucket:
            raise ValueError("S3_BUCKET is required when STORAGE_BACKEND=s3")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
