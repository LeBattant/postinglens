import base64

import pytest
from pydantic import ValidationError

from app.core.config import MAX_UPLOAD_BYTES, Settings

# Lambda's limit for a synchronous request event (ADR-022).
LAMBDA_EVENT_LIMIT_BYTES = 6 * 1024 * 1024


def test_settings_read_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db.example:5432/x")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    settings = Settings(_env_file=None)  # ignore any local .env

    assert settings.database_url == "postgresql+psycopg://u:p@db.example:5432/x"
    assert settings.log_level == "DEBUG"


def test_empty_optional_values_mean_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("OPENAI_REASONING_EFFORT", " ")
    monkeypatch.setenv("S3_BUCKET", "")

    settings = Settings(_env_file=None)

    assert settings.openai_api_key is None
    assert settings.openai_reasoning_effort is None
    assert settings.s3_bucket is None


def test_api_key_is_hidden_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-very-secret")

    settings = Settings(_env_file=None)

    assert "sk-very-secret" not in repr(settings)
    assert settings.openai_api_key is not None
    assert settings.openai_api_key.get_secret_value() == "sk-very-secret"


def test_largest_upload_fits_in_a_lambda_event_once_base64_encoded() -> None:
    encoded = len(base64.b64encode(b"x" * MAX_UPLOAD_BYTES))
    # The rest of the event: multipart boundaries and part headers, HTTP headers, the event's
    # own JSON. A few KB in practice; 64 KB leaves a wide margin.
    rest_of_event = 64 * 1024

    assert Settings(_env_file=None).max_upload_bytes == MAX_UPLOAD_BYTES
    assert encoded + rest_of_event < LAMBDA_EVENT_LIMIT_BYTES


def test_upload_limit_cannot_be_raised_past_what_lambda_accepts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MAX_UPLOAD_BYTES", str(MAX_UPLOAD_BYTES + 1))

    with pytest.raises(ValidationError, match="max_upload_bytes"):
        Settings(_env_file=None)
