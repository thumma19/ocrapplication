"""Unit tests for the OCRResult data model."""

from __future__ import annotations

from pathlib import Path

from ocr_engine.core.result import OCRResult, PageResult, ProcessingStatus


class TestPageResult:
    """Tests for the PageResult dataclass."""

    def test_default_values(self) -> None:
        page = PageResult(page_number=1)
        assert page.text == ""
        assert page.error is None
        assert page.success is True

    def test_failure(self) -> None:
        page = PageResult(page_number=2, text="", error="OCR failed", success=False)
        assert not page.success
        assert page.error == "OCR failed"


class TestOCRResult:
    """Tests for the OCRResult dataclass."""

    def test_combined_text_single_page(self) -> None:
        result = OCRResult(
            input_path=Path("test.png"),
            pages=[PageResult(page_number=1, text="Hello World")],
            total_pages=1,
            successful_pages=1,
        )
        assert result.combined_text == "Hello World"

    def test_combined_text_multi_page(self) -> None:
        result = OCRResult(
            input_path=Path("test.pdf"),
            pages=[
                PageResult(page_number=1, text="Page 1"),
                PageResult(page_number=2, text="Page 2"),
            ],
            total_pages=2,
            successful_pages=2,
        )
        assert result.combined_text == "Page 1\n\nPage 2"

    def test_combined_text_skips_failed_pages(self) -> None:
        result = OCRResult(
            input_path=Path("test.pdf"),
            pages=[
                PageResult(page_number=1, text="Page 1"),
                PageResult(page_number=2, text="", success=False),
                PageResult(page_number=3, text="Page 3"),
            ],
            total_pages=3,
            successful_pages=2,
        )
        assert result.combined_text == "Page 1\n\nPage 3"

    def test_has_errors_success(self) -> None:
        result = OCRResult(input_path=Path("test.png"), status=ProcessingStatus.SUCCESS)
        assert not result.has_errors

    def test_has_errors_failed(self) -> None:
        result = OCRResult(input_path=Path("test.png"), status=ProcessingStatus.FAILED)
        assert result.has_errors

    def test_has_errors_partial(self) -> None:
        result = OCRResult(input_path=Path("test.png"), status=ProcessingStatus.PARTIAL)
        assert result.has_errors

    def test_summary_success(self) -> None:
        result = OCRResult(
            input_path=Path("test.png"),
            status=ProcessingStatus.SUCCESS,
            total_pages=1,
            processing_time_seconds=2.5,
        )
        summary = result.summary()
        assert "[OK]" in summary
        assert "test.png" in summary

    def test_summary_failed(self) -> None:
        result = OCRResult(
            input_path=Path("test.png"),
            status=ProcessingStatus.FAILED,
            error="connection error",
        )
        summary = result.summary()
        assert "[FAILED]" in summary
        assert "connection error" in summary

    def test_summary_skipped(self) -> None:
        result = OCRResult(
            input_path=Path("test.png"),
            status=ProcessingStatus.SKIPPED,
        )
        assert "[SKIPPED]" in result.summary()
