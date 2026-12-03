"""Logging setup shared by the whole application."""
import logging
import sys

from app.core.config import settings


def configure_logging() -> None:
    root = logging.getLogger()
    if getattr(configure_logging, "_done", False):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s", "%Y-%m-%d %H:%M:%S")
    )
    root.handlers = [handler]
    root.setLevel(settings.LOG_LEVEL.upper())
    # SQLAlchemy is noisy at INFO; keep it at WARNING unless debugging.
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    configure_logging._done = True  # type: ignore[attr-defined]
