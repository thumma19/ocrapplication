"""Shared fixtures and mocks for the OCR Engine test suite."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from PIL import Image

from ocr_engine.config.schema import (
    AppConfig,
    LoggingConfig,
    OCRMode,
    OllamaConfig,
    OutputConfig,
    OutputFormat,
    ProcessingConfig,
    RetryConfig,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir() -> Path:
    """Return the path to the test fixtures directory."""
    return FIXTURES_DIR


@pytest.fixture
def sample_image_path(fixtures_dir: Path) -> Path:
    """Return the path to the sample test image."""
    return fixtures_dir / "sample_image.png"


@pytest.fixture
def sample_pdf_path(fixtures_dir: Path) -> Path:
    """Return the path to the sample test PDF."""
    return fixtures_dir / "sample_pdf.pdf"


@pytest.fixture
def minimal_png_bytes() -> bytes:
    """Generate a minimal valid PNG image as bytes."""
    img = Image.new("RGB", (50, 50), color="white")
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture
def default_config() -> AppConfig:
    """Create a default AppConfig for testing."""
    return AppConfig(
        ollama=OllamaConfig(
            host="http://localhost:11434",
            model="deepseek-ocr",
            timeout=30,
            warmup=False,
        ),
        processing=ProcessingConfig(
            dpi=150,
            max_workers=1,
            skip_existing=False,
            recursive=False,
        ),
        output=OutputConfig(
            format=OutputFormat.MARKDOWN,
            mode=OCRMode.MARKDOWN,
            directory=None,
        ),
        retry=RetryConfig(
            max_attempts=1,
            base_delay=0.1,
            backoff_multiplier=1.0,
            max_delay=1.0,
        ),
        logging=LoggingConfig(
            level="WARNING",
        ),
    )


@pytest.fixture
def fast_retry_config() -> RetryConfig:
    """Create a RetryConfig with minimal delays for testing."""
    return RetryConfig(
        max_attempts=3,
        base_delay=0.1,
        backoff_multiplier=1.0,
        max_delay=1.0,
    )


@pytest.fixture
def mock_ollama_client() -> MagicMock:
    """Create a mock OllamaClient."""
    mock = MagicMock()
    mock.check_health.return_value = {
        "host": "http://localhost:11434",
        "model": "deepseek-ocr",
        "server_reachable": True,
        "model_available": True,
    }
    mock.warmup.return_value = None
    mock.process_image.return_value = "Extracted text from image"
    mock.process_image_bytes.return_value = "Extracted text from image bytes"
    mock.ensure_model_available.return_value = None
    return mock


@pytest.fixture
def temp_dir(tmp_path: Path) -> Path:
    """Return a temporary directory for test output."""
    return tmp_path
