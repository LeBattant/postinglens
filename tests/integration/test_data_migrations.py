"""Data migrations, run against real rows.

The CI "migrations" job runs every migration on an empty database, which proves the DDL but not
an UPDATE over stored JSON. These tests create a scratch database in the test container, migrate
it to the revision before, insert rows in the old shape, then upgrade and downgrade.
"""

import json
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text

from app.services.requirements import PostingRequirements

ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"
BEFORE = "c4cc594fec85"
LANGUAGES_REQUIRED = "54c2b88ce8a2"


def _config(url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logger"] = False
    return config


@pytest.fixture
def scratch_url(engine: Engine) -> Iterator[str]:
    name = f"migration_{uuid.uuid4().hex[:8]}"
    admin = engine.execution_options(isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    yield engine.url.set(database=name).render_as_string(hide_password=False)
    with admin.connect() as connection:
        connection.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))


def _v1_requirements(languages: list[dict[str, Any]]) -> dict[str, Any]:
    """An extraction as extract_v1 stored it: languages without `required`."""
    return {
        "title": "Backend Engineer",
        "company": "Acme",
        "location": None,
        "work_mode": "remote",
        "seniority": None,
        "required_skills": ["Python"],
        "nice_to_have_skills": [],
        "years_of_experience": {"min": None, "max": None},
        "education": None,
        "languages": languages,
        "deadline": None,
    }


def _insert_extractions(engine: Engine, datas: list[dict[str, Any] | None]) -> list[uuid.UUID]:
    with engine.begin() as connection:
        user_id = connection.execute(
            text("INSERT INTO users (id, name) VALUES (gen_random_uuid(), 'm') RETURNING id")
        ).scalar_one()
        posting_id = connection.execute(
            text(
                "INSERT INTO postings (id, user_id, source, raw_text) "
                "VALUES (gen_random_uuid(), :user, 'text', 'x') RETURNING id"
            ),
            {"user": user_id},
        ).scalar_one()
        return [
            connection.execute(
                text(
                    "INSERT INTO extractions (id, posting_id, status, data, prompt_version, model) "
                    "VALUES (gen_random_uuid(), :posting, :status, CAST(:data AS jsonb), "
                    "'extract_v1', 'm') RETURNING id"
                ),
                {
                    "posting": posting_id,
                    "status": "failed" if data is None else "succeeded",
                    "data": None if data is None else json.dumps(data),
                },
            ).scalar_one()
            for data in datas
        ]


def _data(engine: Engine, extraction_id: uuid.UUID) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT data FROM extractions WHERE id = :id"), {"id": extraction_id}
        ).scalar_one()


def test_stored_languages_get_required_true_and_lose_it_on_downgrade(scratch_url: str) -> None:
    config = _config(scratch_url)
    command.upgrade(config, BEFORE)
    engine = create_engine(scratch_url)
    try:
        with_languages, without_languages, failed = _insert_extractions(
            engine,
            [
                _v1_requirements(
                    [{"language": "English", "level": "C1"}, {"language": "Dutch", "level": None}]
                ),
                _v1_requirements([]),
                None,  # a failed extraction has no data
            ],
        )

        command.upgrade(config, LANGUAGES_REQUIRED)

        migrated = _data(engine, with_languages)
        assert migrated["languages"] == [
            {"language": "English", "level": "C1", "required": True},
            {"language": "Dutch", "level": None, "required": True},
        ]
        assert migrated["title"] == "Backend Engineer"  # nothing else touched
        PostingRequirements.model_validate(migrated)  # readable with the new schema again
        assert _data(engine, without_languages)["languages"] == []
        assert _data(engine, failed) is None

        command.downgrade(config, BEFORE)

        assert _data(engine, with_languages)["languages"] == [
            {"language": "English", "level": "C1"},
            {"language": "Dutch", "level": None},
        ]
    finally:
        engine.dispose()
