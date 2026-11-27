from functools import lru_cache
from typing import Literal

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


@lru_cache
def get_settings() -> Settings:
    return Settings()
