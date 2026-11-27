"""Checks the live scripts run before spending anything on API calls."""

import sys

from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.db.session import get_sessionmaker


def require_database() -> None:
    """Exit with a clear message if Postgres is not reachable. Runs before any OpenAI call, so a
    stopped database never costs money or ends in a long traceback."""
    try:
        with get_sessionmaker()() as db:
            db.execute(text("SELECT 1"))
    except OperationalError:
        sys.exit(
            "The database is not reachable (DATABASE_URL in .env).\n"
            "Start it with `make up`, then run `make migrate seed` if it is new."
        )
