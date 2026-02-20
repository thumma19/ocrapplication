"""Structured logging configuration for the OCR Engine.

Sets up a consistent logging format across all modules with support for
structured (key=value) and simple output formats, optional file logging,
and configurable log levels.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from ocr_engine.config.schema import LogFormat, LoggingConfig

_STRUCTURED_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_SIMPLE_FORMAT = "%(levelname)s: %(message)s"
_DATE_FORMAT = "%Y-%m-%dT%H:%M:%S"

_configured = False


def configure_logging(config: LoggingConfig) -> None:
    """Configure the root logger based on the application's logging settings.

    This function is idempotent — calling it multiple times with different
    configs will reconfigure the handlers each time.

    Args:
        config: Logging configuration section from AppConfig.
    """
    global _configured  # noqa: PLW0603

    root_logger = logging.getLogger()
    root_logger.setLevel(config.level)

    # Remove existing handlers to allow reconfiguration
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        handler.close()

    fmt = _STRUCTURED_FORMAT if config.format == LogFormat.STRUCTURED else _SIMPLE_FORMAT
    formatter = logging.Formatter(fmt, datefmt=_DATE_FORMAT)

    # Console handler (stderr)
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # Optional file handler
    if config.file is not None:
        file_path = Path(config.file)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(file_path, encoding="utf-8")
        file_handler.setFormatter(logging.Formatter(_STRUCTURED_FORMAT, datefmt=_DATE_FORMAT))
        root_logger.addHandler(file_handler)

    # Suppress noisy third-party loggers
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """Get a named logger.

    Args:
        name: Logger name, typically ``__name__`` of the calling module.

    Returns:
        A configured Logger instance.
    """
    return logging.getLogger(name)
