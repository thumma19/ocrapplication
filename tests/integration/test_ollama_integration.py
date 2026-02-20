"""Integration tests requiring a running Ollama instance.

These tests are skipped by default. Run with: pytest -m integration
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ocr_engine.config.schema import AppConfig, OCRMode
from ocr_engine.core.engine import OCREngine
from ocr_engine.models.ollama_client import OllamaClient

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


@pytest.fixture
def integration_config() -> AppConfig:
    """Config suitable for integration tests."""
    return AppConfig()


@pytest.mark.integration
class TestOllamaClientIntegration:
    """Integration tests for the Ollama client."""

    def test_health_check(self, integration_config: AppConfig) -> None:
        client = OllamaClient(integration_config)
        health = client.check_health()
        assert health["server_reachable"] is True

    def test_warmup(self, integration_config: AppConfig) -> None:
        client = OllamaClient(integration_config)
        client.warmup()

    def test_process_image(self, integration_config: AppConfig) -> None:
        sample_image = FIXTURES_DIR / "sample_image.png"
        if not sample_image.is_file():
            pytest.skip("Sample image not found")
        client = OllamaClient(integration_config)
        result = client.process_image(sample_image, OCRMode.MARKDOWN)
        assert len(result) > 0


@pytest.mark.integration
class TestEngineIntegration:
    """Integration tests for the full engine."""

    def test_process_single_image(self, integration_config: AppConfig, tmp_path: Path) -> None:
        sample_image = FIXTURES_DIR / "sample_image.png"
        if not sample_image.is_file():
            pytest.skip("Sample image not found")
        integration_config.output.directory = tmp_path
        engine = OCREngine(integration_config)
        batch = engine.run(sample_image)
        assert batch.total_files == 1
        assert batch.successful >= 1

    def test_process_single_pdf(self, integration_config: AppConfig, tmp_path: Path) -> None:
        sample_pdf = FIXTURES_DIR / "sample_pdf.pdf"
        if not sample_pdf.is_file():
            pytest.skip("Sample PDF not found")
        integration_config.output.directory = tmp_path
        engine = OCREngine(integration_config)
        batch = engine.run(sample_pdf)
        assert batch.total_files == 1
