"""Unit tests for the output formatter."""

from __future__ import annotations

from ocr_engine.output.formatter import (
    clean_markdown_text,
    clean_ocr_text,
    strip_grounding_tags,
)


class TestStripGroundingTags:
    """Tests for the strip_grounding_tags function."""

    def test_removes_ref_tags(self) -> None:
        text = "Hello <|ref|>world<|/ref|> there"
        assert strip_grounding_tags(text) == "Hello world there"

    def test_removes_det_tags_with_coordinates(self) -> None:
        text = "text<|det|>[[100, 200, 50, 30]]<|/det|>"
        assert strip_grounding_tags(text) == "text"

    def test_removes_grounding_prefix(self) -> None:
        text = "<|grounding|>Convert the document."
        assert strip_grounding_tags(text) == "Convert the document."

    def test_removes_all_tag_types(self) -> None:
        text = (
            "<|grounding|>Some <|ref|>text<|/ref|>"
            "<|det|>[[1,2,3,4]]<|/det|> here"
        )
        assert strip_grounding_tags(text) == "Some text here"

    def test_removes_multiple_ref_det_pairs(self) -> None:
        text = (
            "<|ref|>word1<|/ref|><|det|>[[1,2,3,4]]<|/det|> "
            "<|ref|>word2<|/ref|><|det|>[[5,6,7,8]]<|/det|>"
        )
        assert strip_grounding_tags(text) == "word1 word2"

    def test_no_tags_passthrough(self) -> None:
        text = "Normal text without any tags"
        assert strip_grounding_tags(text) == text

    def test_empty_string(self) -> None:
        assert strip_grounding_tags("") == ""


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

    def test_strips_grounding_tags(self) -> None:
        text = "Hello <|ref|>world<|/ref|><|det|>[[1,2,3,4]]<|/det|>"
        result = clean_ocr_text(text)
        assert "<|ref|>" not in result
        assert "<|det|>" not in result
        assert "Hello world" in result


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
