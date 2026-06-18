"""Logging configuration for the ETL pipeline."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any


def setup_logging(config: dict[str, Any] | None = None) -> logging.Logger:
    """
    Configure application-wide logging with console and file handlers.

    Args:
        config: Optional configuration dictionary with logging settings.

    Returns:
        Configured root logger.
    """
    log_config = (config or {}).get("logging", {})
    level_name = log_config.get("level", "INFO")
    log_format = log_config.get(
        "format",
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )
    log_file = log_config.get("file")
    max_bytes = log_config.get("max_bytes", 10_485_760)
    backup_count = log_config.get("backup_count", 5)

    level = getattr(logging, level_name.upper(), logging.INFO)
    formatter = logging.Formatter(log_format)

    root_logger = logging.getLogger("etl_pipeline")
    root_logger.setLevel(level)

    if root_logger.handlers:
        return root_logger

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_path,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    return root_logger
