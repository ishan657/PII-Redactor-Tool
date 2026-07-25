"""
logger.py - Centralised logging configuration for PII Redaction Tool.

Import ``get_logger`` wherever you need a named logger.  All loggers share
the same handlers so output is consistent across modules.
"""

import logging
import sys
from pathlib import Path

from config import LOG_LEVEL, LOG_FILE

# ---------------------------------------------------------------------------
# Formatter
# ---------------------------------------------------------------------------
_FMT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FMT = "%Y-%m-%d %H:%M:%S"


def _build_handlers() -> list[logging.Handler]:
    """Create console + rotating-file handlers (called once at import time)."""
    formatter = logging.Formatter(_FMT, datefmt=_DATE_FMT)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)

    return [console, file_handler]


# Attach handlers to the root logger exactly once
_root = logging.getLogger()
if not _root.handlers:
    _root.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    for _h in _build_handlers():
        _root.addHandler(_h)


def get_logger(name: str) -> logging.Logger:
    """Return a child logger with *name*.

    Args:
        name: Typically ``__name__`` of the calling module.

    Returns:
        A :class:`logging.Logger` instance inheriting root configuration.
    """
    return logging.getLogger(name)
