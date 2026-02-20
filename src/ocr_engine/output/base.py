"""Abstract base class for output writers.

Writers are responsible for formatting and persisting OCR results
to disk in the appropriate file format.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from ocr_engine.core.result import OCRResult


class BaseWriter(ABC):
    """Abstract writer that persists OCR results to a file.

    Subclasses implement format-specific serialization (plain text,
    markdown with YAML front-matter, etc.).
    """

    @abstractmethod
    def write(self, result: OCRResult, output_path: Path) -> None:
        """Write the OCR result to the given output path.

        Args:
            result: The OCR processing result to persist.
            output_path: Destination file path.

        Raises:
            OutputWriteError: If writing fails.
        """

    @property
    @abstractmethod
    def extension(self) -> str:
        """Return the file extension for this writer's output format."""
