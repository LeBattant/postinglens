from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The largest upload that still fits in a Lambda request event once base64-encoded (ADR-022).
MAX_UPLOAD_BYTES = 4 * 1024 * 1024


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

    # Uploads larger than this are rejected with 413. On AWS a request reaches Lambda as one
    # event of at most 6 MB, with the file base64-encoded (a third larger): a 4 MB file is about
    # 5.6 MB, so 4 MB is the most that fits with room for the rest of the request (ADR-022).
    # The same limit applies locally, so a file accepted in development is accepted on AWS.
    max_upload_bytes: int = Field(default=MAX_UPLOAD_BYTES, ge=1, le=MAX_UPLOAD_BYTES)

    # OpenAI. The key is optional so the API starts (and tests run) without one; endpoints that
    # need the LLM fail with 502 until it is set. SecretStr keeps it out of reprs and logs.
    openai_api_key: SecretStr | None = None
    openai_chat_model: str = "gpt-5.4-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    # Reasoning effort for GPT-5-family models; None sends nothing (for models without it).
    # "low" keeps latency down: an extraction is one synchronous request (ADR-022).
    openai_reasoning_effort: Literal["minimal", "low", "medium", "high"] | None = "low"
    # Per attempt. Attempts include the first try, so 4 = up to 3 retries.
    openai_timeout_seconds: float = 25.0
    openai_max_attempts: int = 4

    # Rate limiting, a token bucket per API key (ADR-015). Every authenticated request costs 1
    # token; requests that call the LLM cost rate_limit_llm_cost in total, since they are what
    # costs money. Defaults: bursts of 60, refilled at 60 tokens a minute, so about 6 LLM requests
    # a minute once the burst is used up.
    rate_limit_enabled: bool = True
    rate_limit_capacity: int = Field(default=60, ge=1)
    rate_limit_refill_per_minute: float = Field(default=60.0, gt=0)
    rate_limit_llm_cost: int = Field(default=10, ge=1)

    @field_validator("openai_api_key", "openai_reasoning_effort", "s3_bucket", mode="before")
    @classmethod
    def _empty_means_unset(cls, value: object) -> object:
        # `OPENAI_API_KEY=` in .env arrives as "", not as a missing value. Without this, an empty
        # key would count as configured and fail later with a confusing 401 from OpenAI.
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _llm_cost_fits_in_the_bucket(self) -> Self:
        # Otherwise every LLM request would be refused forever.
        if self.rate_limit_llm_cost > self.rate_limit_capacity:
            raise ValueError("RATE_LIMIT_LLM_COST cannot be larger than RATE_LIMIT_CAPACITY")
        return self

    @model_validator(mode="after")
    def _s3_needs_a_bucket(self) -> Self:
        if self.storage_backend == "s3" and not self.s3_bucket:
            raise ValueError("S3_BUCKET is required when STORAGE_BACKEND=s3")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
