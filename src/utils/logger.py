"""
logger.py – Centralised logging with rotating file handler + console output.

Usage:
    from src.utils.logger import get_logger
    log = get_logger(__name__)
    log.info("Hello")
"""

import logging
import os
from logging.handlers import RotatingFileHandler

from src.utils.constants import LOG_FILE_PATH, LOGS_DIR

# Ensure log directory exists
os.makedirs(LOGS_DIR, exist_ok=True)

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
_MAX_LOG_SIZE = 5 * 1024 * 1024  # 5 MB
_BACKUP_COUNT = 3


def get_logger(name: str, level: int = logging.DEBUG) -> logging.Logger:
    """Return a configured logger instance for the given module *name*."""
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger  # already configured

    logger.setLevel(level)
    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    # --- Console handler ---
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(formatter)
    logger.addHandler(console)

    # --- Rotating file handler ---
    try:
        file_handler = RotatingFileHandler(
            LOG_FILE_PATH, maxBytes=_MAX_LOG_SIZE, backupCount=_BACKUP_COUNT
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        logger.warning("Could not create log file at %s", LOG_FILE_PATH)

    return logger
