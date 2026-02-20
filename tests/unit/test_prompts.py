"""Unit tests for OCR prompt templates."""

from __future__ import annotations

import pytest

from ocr_engine.config.schema import OCRMode
from ocr_engine.models.prompts import WARMUP_PROMPT, get_prompt


class TestGetPrompt:
    """Tests for the get_prompt function."""

    def test_markdown_mode(self) -> None:
        prompt = get_prompt(OCRMode.MARKDOWN)
        assert "<|grounding|>" not in prompt
        assert "markdown" in prompt.lower()

    def test_extract_mode(self) -> None:
        prompt = get_prompt(OCRMode.EXTRACT)
        assert "OCR" in prompt

    def test_table_mode(self) -> None:
        prompt = get_prompt(OCRMode.TABLE)
        assert "<|grounding|>" not in prompt
        assert "table" in prompt.lower()

    def test_no_grounding_prefix_in_any_prompt(self) -> None:
        """Ensure no prompts use the grounding prefix to avoid bbox tag pollution."""
        for mode in OCRMode:
            prompt = get_prompt(mode)
            assert "<|grounding|>" not in prompt, (
                f"Prompt for {mode.value} should not contain <|grounding|> prefix"
            )

    def test_all_modes_return_non_empty(self) -> None:
        for mode in OCRMode:
            prompt = get_prompt(mode)
            assert len(prompt) > 0

    def test_warmup_prompt_is_minimal(self) -> None:
        assert len(WARMUP_PROMPT) > 0
        assert len(WARMUP_PROMPT) < 100
