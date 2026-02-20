"""Data model for OCR processing results.

Captures the outcome of processing a single document, including extracted
text, metadata, timing information, and any errors encountered.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class ProcessingStatus(str, Enum):
    """Status of a document processing operation."""

    SUCCESS = "success"
    PARTIAL = "partial"  # some pages succeeded, some failed
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class PageResult:
    """Result of OCR processing for a single page/image."""

    page_number: int
    text: str = ""
    error: str | None = None
    success: bool = True


@dataclass
class OCRResult:
    """Complete result of processing a single document.

    Attributes:
        input_path: Path to the source document.
        output_path: Path where the output was written (or would be written).
        status: Overall processing status.
        pages: Per-page OCR results.
        total_pages: Total number of pages/images in the document.
        successful_pages: Count of successfully processed pages.
        error: Top-level error message if processing failed entirely.
        processing_time_seconds: Wall-clock time for the entire operation.
    """

    input_path: Path
    output_path: Path | None = None
    status: ProcessingStatus = ProcessingStatus.SUCCESS
    pages: list[PageResult] = field(default_factory=list)
    total_pages: int = 0
    successful_pages: int = 0
    error: str | None = None
    processing_time_seconds: float = 0.0

    @property
    def combined_text(self) -> str:
        """Return all page texts joined with double newlines."""
        return "\n\n".join(
            page.text for page in self.pages if page.success and page.text
        )

    @property
    def has_errors(self) -> bool:
        """True if any page failed or the top-level status is not SUCCESS."""
        return self.status != ProcessingStatus.SUCCESS

    def summary(self) -> str:
        """Return a human-readable summary line."""
        if self.status == ProcessingStatus.SKIPPED:
            return f"[SKIPPED] {self.input_path.name}"
        if self.status == ProcessingStatus.FAILED:
            reason = self.error or "unknown error"
            return f"[FAILED]  {self.input_path.name}: {reason}"
        if self.status == ProcessingStatus.PARTIAL:
            return (
                f"[PARTIAL] {self.input_path.name}: "
                f"{self.successful_pages}/{self.total_pages} pages "
                f"({self.processing_time_seconds:.1f}s)"
            )
        return (
            f"[OK]      {self.input_path.name}: "
            f"{self.total_pages} page(s) "
            f"({self.processing_time_seconds:.1f}s)"
        )
