from fastapi import FastAPI

from app.api import extractions, health, matches, postings, profiles, users
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="0.1.0")
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(users.router)
    app.include_router(postings.router)
    app.include_router(extractions.router)
    app.include_router(profiles.router)
    app.include_router(matches.router)
    return app


# Process-level setup, run once when uvicorn (or the Lambda handler) imports this module.
# Kept out of create_app() so building an app in a test does not rewire global logging.
configure_logging(get_settings().log_level)
app = create_app()
