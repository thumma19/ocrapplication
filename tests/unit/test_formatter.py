"""Unit tests for the output formatter."""

from __future__ import annotations

from ocr_engine.output.formatter import clean_markdown_text, clean_ocr_text


class TestCleanOCRText:
    """Tests for the clean_ocr_text function."""

    def test_empty_string(self) -> None:
        assert clean_ocr_text("") == ""

    def test_strips_trailing_whitespace(self) -> None:
        result = clean_ocr_text("hello   \nworld   ")
        assert result == "hello\nworld\n"

    def test_collapses_excessive_blank_lines(self) -> None:
        result = clean_ocr_text("a\n\n\n\n\nb")
        assert result == "a\n\n\nb\n"

    def test_preserves_double_blank_lines(self) -> None:
        result = clean_ocr_text("a\n\n\nb")
        assert result == "a\n\n\nb\n"

    def test_normalizes_crlf(self) -> None:
        result = clean_ocr_text("hello\r\nworld\r\n")
        assert "\r" not in result
        assert result == "hello\nworld\n"

    def test_ends_with_newline(self) -> None:
        result = clean_ocr_text("hello")
        assert result.endswith("\n")

    def test_strips_leading_trailing_blanks(self) -> None:
        result = clean_ocr_text("\n\n\nhello\n\n\n")
        assert result == "hello\n"


class TestCleanMarkdownText:
    """Tests for the clean_markdown_text function."""

    def test_empty_string(self) -> None:
        assert clean_markdown_text("") == ""

    def test_adds_blank_line_before_heading(self) -> None:
        result = clean_markdown_text("paragraph\n## Heading")
        assert "paragraph\n\n## Heading" in result

    def test_adds_blank_line_after_heading(self) -> None:
        result = clean_markdown_text("## Heading\nparagraph")
        assert "## Heading\n\nparagraph" in result

    def test_inherits_base_cleanup(self) -> None:
        result = clean_markdown_text("hello   \r\nworld")
        assert "\r" not in result
        assert result.endswith("\n")
