"""Unit tests for logging configuration."""

from __future__ import annotations

import logging

from ocr_engine.config.schema import LogFormat, LoggingConfig
from ocr_engine.utils.logging_config import configure_logging, get_logger


class TestConfigureLogging:
    """Tests for the configure_logging function."""

    def test_sets_log_level(self) -> None:
        config = LoggingConfig(level="DEBUG")
        configure_logging(config)
        root = logging.getLogger()
        assert root.level == logging.DEBUG

    def test_structured_format(self) -> None:
        config = LoggingConfig(format=LogFormat.STRUCTURED)
        configure_logging(config)
        root = logging.getLogger()
        assert len(root.handlers) > 0

    def test_simple_format(self) -> None:
        config = LoggingConfig(format=LogFormat.SIMPLE)
        configure_logging(config)
        root = logging.getLogger()
        assert len(root.handlers) > 0

    def test_file_handler(self, tmp_path) -> None:
        log_file = tmp_path / "test.log"
        config = LoggingConfig(file=log_file)
        configure_logging(config)
        root = logging.getLogger()
        # Should have at least 2 handlers (console + file)
        assert len(root.handlers) >= 2

    def test_reconfiguration(self) -> None:
        config1 = LoggingConfig(level="DEBUG")
        configure_logging(config1)
        config2 = LoggingConfig(level="WARNING")
        configure_logging(config2)
        root = logging.getLogger()
        assert root.level == logging.WARNING


class TestGetLogger:
    """Tests for the get_logger function."""

    def test_returns_named_logger(self) -> None:
        logger = get_logger("test.module")
        assert logger.name == "test.module"
        assert isinstance(logger, logging.Logger)
