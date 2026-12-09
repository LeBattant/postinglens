"""The Lambda migrate mode's Alembic call (ADR-024), against the test database."""

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, text

from app.db.migrate import ALEMBIC_INI, upgrade_to_head


def test_upgrade_to_head_reaches_the_newest_revision(engine: Engine) -> None:
    # The session fixture has already migrated this database, so this is what a deploy without
    # a new migration does: it must succeed and leave the database at head.
    url = engine.url.render_as_string(hide_password=False)

    revision = upgrade_to_head(url)

    with engine.connect() as connection:
        current = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    head = ScriptDirectory.from_config(Config(str(ALEMBIC_INI))).get_current_head()
    assert revision == current == head
