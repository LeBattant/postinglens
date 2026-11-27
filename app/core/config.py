from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import model_validator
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

    @model_validator(mode="after")
    def _s3_needs_a_bucket(self) -> Self:
        if self.storage_backend == "s3" and not self.s3_bucket:
            raise ValueError("S3_BUCKET is required when STORAGE_BACKEND=s3")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
