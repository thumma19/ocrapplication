"""Plain text output writer.

Writes OCR results as plain .txt files with basic header metadata.
"""

from __future__ import annotations

import logging
from pathlib import Path

from ocr_engine.core.result import OCRResult
from ocr_engine.exceptions.errors import OutputWriteError
from ocr_engine.output.base import BaseWriter
from ocr_engine.output.formatter import clean_ocr_text

logger = logging.getLogger(__name__)


class TextWriter(BaseWriter):
    """Writes OCR results as plain text files.

    Output format:
    - The combined text from all pages, separated by double newlines
    - Post-processing cleanup applied via the formatter
    """

    @property
    def extension(self) -> str:
        return ".txt"

    def write(self, result: OCRResult, output_path: Path) -> None:
        """Write OCR result as a plain text file.

        Args:
            result: The OCR result to write.
            output_path: Destination file path.

        Raises:
            OutputWriteError: If writing fails.
        """
        content = clean_ocr_text(result.combined_text)

        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(content, encoding="utf-8")
            logger.info("Wrote text output to '%s' (%d bytes)", output_path, len(content))
        except OSError as exc:
            raise OutputWriteError(output_path, cause=exc) from exc
