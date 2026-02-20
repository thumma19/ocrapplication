"""Unit tests for output writers."""

from __future__ import annotations

from pathlib import Path

import pytest

from ocr_engine.core.result import OCRResult, PageResult, ProcessingStatus
from ocr_engine.output.markdown_writer import MarkdownWriter
from ocr_engine.output.text_writer import TextWriter


def _make_result(text: str = "Hello World", pages: int = 1) -> OCRResult:
    """Helper to create a minimal OCRResult for testing."""
    return OCRResult(
        input_path=Path("test.png"),
        output_path=Path("test.md"),
        status=ProcessingStatus.SUCCESS,
        pages=[PageResult(page_number=i + 1, text=text, success=True) for i in range(pages)],
        total_pages=pages,
        successful_pages=pages,
        processing_time_seconds=1.5,
    )


class TestTextWriter:
    """Tests for the TextWriter."""

    def test_extension(self) -> None:
        writer = TextWriter()
        assert writer.extension == ".txt"

    def test_write_creates_file(self, tmp_path: Path) -> None:
        writer = TextWriter()
        result = _make_result("Hello World")
        output = tmp_path / "output.txt"
        writer.write(result, output)
        assert output.is_file()
        content = output.read_text()
        assert "Hello World" in content

    def test_write_creates_parent_dirs(self, tmp_path: Path) -> None:
        writer = TextWriter()
        result = _make_result("content")
        output = tmp_path / "nested" / "dir" / "output.txt"
        writer.write(result, output)
        assert output.is_file()

    def test_write_multi_page(self, tmp_path: Path) -> None:
        writer = TextWriter()
        result = OCRResult(
            input_path=Path("multi.pdf"),
            status=ProcessingStatus.SUCCESS,
            pages=[
                PageResult(page_number=1, text="Page 1 content", success=True),
                PageResult(page_number=2, text="Page 2 content", success=True),
            ],
            total_pages=2,
            successful_pages=2,
        )
        output = tmp_path / "multi.txt"
        writer.write(result, output)
        content = output.read_text()
        assert "Page 1 content" in content
        assert "Page 2 content" in content


class TestMarkdownWriter:
    """Tests for the MarkdownWriter."""

    def test_extension(self) -> None:
        writer = MarkdownWriter()
        assert writer.extension == ".md"

    def test_write_includes_front_matter(self, tmp_path: Path) -> None:
        writer = MarkdownWriter(ocr_mode="markdown")
        result = _make_result("# Title\n\nSome content")
        output = tmp_path / "output.md"
        writer.write(result, output)
        content = output.read_text()
        assert content.startswith("---\n")
        assert 'source: "test.png"' in content
        assert "pages: 1" in content
        assert 'ocr_mode: "markdown"' in content
        assert "processed_at:" in content
        assert "---" in content

    def test_write_includes_body(self, tmp_path: Path) -> None:
        writer = MarkdownWriter()
        result = _make_result("# Title\n\nBody text here")
        output = tmp_path / "output.md"
        writer.write(result, output)
        content = output.read_text()
        assert "Body text here" in content

    def test_write_creates_parent_dirs(self, tmp_path: Path) -> None:
        writer = MarkdownWriter()
        result = _make_result()
        output = tmp_path / "nested" / "output.md"
        writer.write(result, output)
        assert output.is_file()
