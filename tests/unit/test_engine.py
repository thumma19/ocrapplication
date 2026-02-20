"""Unit tests for the batch engine (with mocked Ollama)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from ocr_engine.config.schema import AppConfig
from ocr_engine.core.engine import BatchResult, OCREngine
from ocr_engine.core.result import ProcessingStatus


class TestBatchResult:
    """Tests for the BatchResult aggregation."""

    def test_empty_batch(self) -> None:
        batch = BatchResult()
        assert batch.all_succeeded
        assert batch.total_files == 0

    def test_add_success(self) -> None:
        from ocr_engine.core.result import OCRResult

        batch = BatchResult()
        result = OCRResult(input_path=Path("a.png"), status=ProcessingStatus.SUCCESS)
        batch.add(result)
        assert batch.successful == 1
        assert batch.failed == 0

    def test_add_failure(self) -> None:
        from ocr_engine.core.result import OCRResult

        batch = BatchResult()
        result = OCRResult(input_path=Path("a.png"), status=ProcessingStatus.FAILED)
        batch.add(result)
        assert batch.failed == 1
        assert not batch.all_succeeded


class TestOCREngine:
    """Tests for the OCREngine with mocked dependencies."""

    @patch("ocr_engine.core.engine.OllamaClient")
    def test_run_single_image(
        self,
        mock_client_cls: MagicMock,
        default_config: AppConfig,
        sample_image_path: Path,
        tmp_path: Path,
    ) -> None:
        # Set output directory to tmp
        default_config.output.directory = tmp_path

        mock_client = mock_client_cls.return_value
        mock_client.ensure_model_available.return_value = None
        mock_client.warmup.return_value = None
        mock_client.process_image_bytes.return_value = "Test OCR output"
        mock_client.check_health.return_value = {
            "server_reachable": True,
            "model_available": True,
        }

        engine = OCREngine(default_config)
        batch = engine.run(sample_image_path)

        assert batch.total_files == 1
        assert batch.successful == 1

    @patch("ocr_engine.core.engine.OllamaClient")
    def test_run_empty_directory(
        self,
        mock_client_cls: MagicMock,
        default_config: AppConfig,
        tmp_path: Path,
    ) -> None:
        mock_client = mock_client_cls.return_value
        engine = OCREngine(default_config)
        batch = engine.run(tmp_path)

        assert batch.total_files == 0
        assert batch.all_succeeded

    @patch("ocr_engine.core.engine.OllamaClient")
    def test_run_directory_with_files(
        self,
        mock_client_cls: MagicMock,
        default_config: AppConfig,
        tmp_path: Path,
    ) -> None:
        from PIL import Image

        default_config.output.directory = tmp_path / "output"

        # Create test images
        for name in ["a.png", "b.png"]:
            img = Image.new("RGB", (100, 100), "white")
            img.save(tmp_path / name)

        mock_client = mock_client_cls.return_value
        mock_client.ensure_model_available.return_value = None
        mock_client.warmup.return_value = None
        mock_client.process_image_bytes.return_value = "OCR text"

        engine = OCREngine(default_config)
        batch = engine.run(tmp_path)

        assert batch.total_files == 2
        assert batch.successful == 2
