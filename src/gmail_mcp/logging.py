"""Structured logging configuration."""

from __future__ import annotations

import logging
import sys
from typing import Optional

from .config import settings


def setup_logging(level: Optional[str] = None) -> None:
    """Configure root and application loggers.

    Uses structured format suitable for production log aggregation.
    """
    log_level = (level or settings.log_level).upper()

    fmt = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
    date_fmt = "%Y-%m-%dT%H:%M:%S%z"

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(fmt, datefmt=date_fmt))

    root = logging.getLogger()
    root.setLevel(log_level)
    root.handlers.clear()
    root.addHandler(handler)

    # Reduce noise from third-party libs
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("googleapiclient").setLevel(logging.WARNING)
    logging.getLogger("google.auth").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)

    logging.getLogger("gmail_mcp").info(
        "Logging initialized — level=%s production=%s", log_level, settings.production
    )
