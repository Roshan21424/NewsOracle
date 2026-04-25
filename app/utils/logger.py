from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from config import settings


def _configure_logger() -> None:

    logger.remove()

    fmt_console = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{line}</cyan> — "
        "<level>{message}</level>"
    )
    fmt_file = "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | " "{name}:{line} — {message}"

    logger.add(
        sys.stdout,
        format=fmt_console,
        level=settings.log_level,
        colorize=True,
        backtrace=True,
        diagnose=not settings.is_production,
    )

    log_path = Path(settings.log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger.add(
        log_path,
        format=fmt_file,
        level=settings.log_level,
        rotation="10 MB",
        retention="7 days",
        compression="zip",
        backtrace=True,
        diagnose=not settings.is_production,
        enqueue=True,
    )


_configure_logger()


def get_logger(name: str):

    return logger.bind(name=name)
