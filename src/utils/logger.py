"""Simple shared logger configuration."""

import sys

from loguru import logger


def configure_logger() -> None:
    """Configure a console logger for development and local debugging."""
    logger.remove()
    logger.add(sys.stdout, level="INFO", enqueue=True, backtrace=False, diagnose=False)


configure_logger()

