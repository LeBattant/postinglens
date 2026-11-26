from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables (and `.env` locally)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "PostingLens"
    environment: str = "local"
    log_level: str = "INFO"

    # Default matches docker-compose.yml so a fresh clone works without a `.env`.
    database_url: str = "postgresql+psycopg://postinglens:postinglens@localhost:5432/postinglens"


@lru_cache
def get_settings() -> Settings:
    return Settings()
