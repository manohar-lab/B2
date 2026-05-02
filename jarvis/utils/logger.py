"""
Jarvis Voice Assistant - Logging Utility
Structured logging with file and console output.
"""

import logging
import sys
from pathlib import Path


_LOG_DIR = Path(__file__).parent.parent / "logs"
_CONFIGURED = False


def _configure_root():
    """One-time root logger setup."""
    global _CONFIGURED
    if _CONFIGURED:
        return
    _CONFIGURED = True

    _LOG_DIR.mkdir(parents=True, exist_ok=True)

    fmt = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s %(name)-25s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)

    # File handler
    file_handler = logging.FileHandler(
        _LOG_DIR / "jarvis.log", encoding="utf-8"
    )
    file_handler.setFormatter(fmt)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    root.addHandler(console)
    root.addHandler(file_handler)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger, configuring the root on first call."""
    _configure_root()
    logger = logging.getLogger(name)
    # Respect LOG_LEVEL from env (imported lazily to avoid circular import)
    import os
    level = os.getenv("LOG_LEVEL", "INFO").upper()
    logger.setLevel(getattr(logging, level, logging.INFO))
    return logger
