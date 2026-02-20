"""PDF to image converter using PyMuPDF (fitz).

Renders each page of a PDF document to a PNG image at a configurable DPI,
producing byte arrays suitable for OCR processing.
"""

from __future__ import annotations

import logging
from pathlib import Path

import fitz  # PyMuPDF

from ocr_engine.config.defaults import SUPPORTED_PDF_EXTENSIONS
from ocr_engine.converters.base import BaseConverter
from ocr_engine.exceptions.errors import PDFConversionError

logger = logging.getLogger(__name__)


class PDFConverter(BaseConverter):
    """Converts PDF files to a list of PNG images (one per page).

    Uses PyMuPDF to render each page at the specified DPI, producing
    high-quality images for OCR processing.

    Args:
        dpi: Resolution for PDF rendering. Higher values produce better
            OCR quality at the cost of memory and processing time.
    """

    def __init__(self, dpi: int = 300) -> None:
        self._dpi = dpi
        # PyMuPDF uses a zoom factor relative to 72 DPI
        self._zoom = dpi / 72.0

    def supports(self, file_path: Path) -> bool:
        """Check if the file is a PDF."""
        return file_path.suffix.lower() in SUPPORTED_PDF_EXTENSIONS

    def convert(self, file_path: Path) -> list[bytes]:
        """Render all pages of a PDF to PNG images.

        Args:
            file_path: Path to the PDF file.

        Returns:
            List of PNG byte arrays, one per page.

        Raises:
            PDFConversionError: If the PDF cannot be opened or rendered.
        """
        if not file_path.is_file():
            raise PDFConversionError(file_path, "PDF file not found")

        try:
            doc = fitz.open(str(file_path))
        except Exception as exc:
            raise PDFConversionError(
                file_path,
                f"Failed to open PDF: {exc}",
            ) from exc

        page_count = len(doc)
        if page_count == 0:
            doc.close()
            raise PDFConversionError(file_path, "PDF contains no pages")

        logger.info(
            "Converting PDF '%s' (%d pages) at %d DPI",
            file_path.name,
            page_count,
            self._dpi,
        )

        images: list[bytes] = []
        try:
            for page_num in range(page_count):
                page = doc[page_num]
                matrix = fitz.Matrix(self._zoom, self._zoom)
                try:
                    pixmap = page.get_pixmap(matrix=matrix, alpha=False)
                    png_bytes = pixmap.tobytes(output="png")
                    images.append(png_bytes)
                    logger.debug(
                        "Rendered page %d/%d (%dx%d px)",
                        page_num + 1,
                        page_count,
                        pixmap.width,
                        pixmap.height,
                    )
                except Exception as exc:
                    raise PDFConversionError(
                        file_path,
                        f"Failed to render page {page_num + 1}: {exc}",
                    ) from exc
        finally:
            doc.close()

        logger.info("PDF conversion complete: %d pages rendered", len(images))
        return images
