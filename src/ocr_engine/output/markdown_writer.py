"""Markdown output writer with YAML front-matter.

Writes OCR results as .md files including metadata in the YAML
front-matter block for traceability and downstream processing.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from ocr_engine.core.result import OCRResult
from ocr_engine.exceptions.errors import OutputWriteError
from ocr_engine.output.base import BaseWriter
from ocr_engine.output.formatter import clean_markdown_text

logger = logging.getLogger(__name__)


class MarkdownWriter(BaseWriter):
    """Writes OCR results as Markdown files with YAML front-matter.

    Output format:
    ```
    ---
    source: <input filename>
    pages: <page count>
    ocr_mode: <mode>
    processed_at: <ISO 8601 timestamp>
    ---

    <OCR content>
    ```
    """

    def __init__(self, ocr_mode: str = "markdown") -> None:
        self._ocr_mode = ocr_mode

    @property
    def extension(self) -> str:
        return ".md"

    def write(self, result: OCRResult, output_path: Path) -> None:
        """Write OCR result as a Markdown file with YAML front-matter.

        Args:
            result: The OCR result to write.
            output_path: Destination file path.

        Raises:
            OutputWriteError: If writing fails.
        """
        body = clean_markdown_text(result.combined_text)
        front_matter = self._build_front_matter(result)
        content = f"{front_matter}\n{body}"

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(content, encoding="utf-8")
            logger.info("Wrote markdown output to '%s' (%d bytes)", output_path, len(content))
        except OSError as exc:
            raise OutputWriteError(output_path, cause=exc) from exc

    def _build_front_matter(self, result: OCRResult) -> str:
        """Build the YAML front-matter block.

        Args:
            result: The OCR result providing metadata.

        Returns:
            A YAML front-matter string including delimiters.
        """
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines = [
            "---",
            f"source: \"{result.input_path.name}\"",
            f"pages: {result.total_pages}",
            f"ocr_mode: \"{self._ocr_mode}\"",
            f"processed_at: \"{timestamp}\"",
            f"processing_time_seconds: {result.processing_time_seconds:.2f}",
            f"status: \"{result.status.value}\"",
            "---",
        ]
        return "\n".join(lines)
