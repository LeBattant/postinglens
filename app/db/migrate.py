"""Apply the migrations from code, for the Lambda "migrate" mode (ADR-024).

The deploy pipeline invokes the new function version with `{"action": "migrate"}` before any
traffic moves to it, so the schema is ready when the new code starts serving. Same Alembic
setup as `alembic upgrade head` from the command line; only the logging is left alone.
"""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory

# alembic.ini sits at the repository root, and at the root of the Lambda image (/var/task).
ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"

logger = logging.getLogger(__name__)


def upgrade_to_head(database_url: str | None = None) -> str:
    """Upgrade the database to the newest revision and return that revision's id.

    Without `database_url`, migrations/env.py uses the app's settings (DATABASE_URL), which on
    AWS come from Secrets Manager.
    """
    config = Config(str(ALEMBIC_INI))
    if database_url is not None:
        config.set_main_option("sqlalchemy.url", database_url)
    # alembic.ini's logging config would replace the app's JSON handler (see env.py).
    config.attributes["configure_logger"] = False

    head = ScriptDirectory.from_config(config).get_current_head()
    logger.info("migrating", extra={"target": head})
    command.upgrade(config, "head")
    logger.info("migrated", extra={"revision": head})
    return head or "base"
