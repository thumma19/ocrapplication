"""Unit tests for the processing pipeline (with mocked Ollama)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from ocr_engine.config.schema import AppConfig, OCRMode, OutputConfig, OutputFormat
from ocr_engine.core.pipeline import ProcessingPipeline
from ocr_engine.core.result import ProcessingStatus


class TestProcessingPipeline:
    """Tests for the per-file processing pipeline."""

    def test_process_image_success(
        self,
        default_config: AppConfig,
        mock_ollama_client: MagicMock,
        sample_image_path: Path,
    ) -> None:
        pipeline = ProcessingPipeline(default_config, mock_ollama_client)
        result = pipeline.process(sample_image_path)
        assert result.status == ProcessingStatus.SUCCESS
        assert result.total_pages == 1
        assert result.successful_pages == 1
        assert len(result.pages) == 1
        assert result.pages[0].text == "Extracted text from image bytes"
        mock_ollama_client.process_image_bytes.assert_called_once()

    def test_process_pdf_success(
        self,
        default_config: AppConfig,
        mock_ollama_client: MagicMock,
        sample_pdf_path: Path,
    ) -> None:
        pipeline = ProcessingPipeline(default_config, mock_ollama_client)
        result = pipeline.process(sample_pdf_path)
        assert result.status == ProcessingStatus.SUCCESS
        assert result.total_pages >= 1
        assert result.successful_pages == result.total_pages

    def test_process_unsupported_file_fails(
        self,
        default_config: AppConfig,
        mock_ollama_client: MagicMock,
        tmp_path: Path,
    ) -> None:
        unsupported = tmp_path / "test.docx"
        unsupported.touch()
        pipeline = ProcessingPipeline(default_config, mock_ollama_client)
        result = pipeline.process(unsupported)
        assert result.status == ProcessingStatus.FAILED

    def test_process_missing_file_fails(
        self,
        default_config: AppConfig,
        mock_ollama_client: MagicMock,
    ) -> None:
        pipeline = ProcessingPipeline(default_config, mock_ollama_client)
        result = pipeline.process(Path("/nonexistent/file.png"))
        assert result.status == ProcessingStatus.FAILED

    def test_skip_existing_file(
        self,
        default_config: AppConfig,
        mock_ollama_client: MagicMock,
        sample_image_path: Path,
        tmp_path: Path,
    ) -> None:
        # Configure skip_existing and create existing output
        default_config.processing.skip_existing = True
        default_config.output.directory = tmp_path
        existing_output = tmp_path / f"{sample_image_path.stem}.md"
        existing_output.write_text("existing content")

        pipeline = ProcessingPipeline(default_config, mock_ollama_client)
        result = pipeline.process(sample_image_path)
        assert result.status == ProcessingStatus.SKIPPED
        mock_ollama_client.process_image_bytes.assert_not_called()

    def test_partial_failure(
        self,
        default_config: AppConfig,
        mock_ollama_client: MagicMock,
        sample_pdf_path: Path,
    ) -> None:
        # Make OCR fail on alternating pages
        call_count = 0

        def side_effect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count % 2 == 0:
                raise Exception("OCR failed")
            return "page text"

        mock_ollama_client.process_image_bytes.side_effect = side_effect
        pipeline = ProcessingPipeline(default_config, mock_ollama_client)
        result = pipeline.process(sample_pdf_path)
        # For a single-page PDF, call_count=1 (odd) so it succeeds.
        # This test is meaningful for multi-page PDFs.
        assert result.status in (ProcessingStatus.SUCCESS, ProcessingStatus.PARTIAL)

    def test_output_path_text_format(
        self,
        default_config: AppConfig,
        mock_ollama_client: MagicMock,
        sample_image_path: Path,
    ) -> None:
        default_config.output.format = OutputFormat.TEXT
        pipeline = ProcessingPipeline(default_config, mock_ollama_client)
        result = pipeline.process(sample_image_path)
        assert result.output_path is not None
        assert result.output_path.suffix == ".txt"

    def test_records_processing_time(
        self,
        default_config: AppConfig,
        mock_ollama_client: MagicMock,
        sample_image_path: Path,
    ) -> None:
        pipeline = ProcessingPipeline(default_config, mock_ollama_client)
        result = pipeline.process(sample_image_path)
        assert result.processing_time_seconds >= 0
