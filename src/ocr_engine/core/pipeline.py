"""Per-file processing pipeline: classify -> convert -> OCR -> write.

This module implements the core processing pipeline for a single document.
It determines the file type, converts it to images if needed, sends each
image to the Ollama model for OCR, and assembles the results.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from ocr_engine.config.defaults import SUPPORTED_IMAGE_EXTENSIONS, SUPPORTED_PDF_EXTENSIONS
from ocr_engine.config.schema import AppConfig, OCRMode, OutputFormat
from ocr_engine.converters.image_preprocessor import ImagePreprocessor
from ocr_engine.converters.pdf_converter import PDFConverter
from ocr_engine.core.result import OCRResult, PageResult, ProcessingStatus
from ocr_engine.exceptions.errors import (
    FileProcessingError,
    OCREngineError,
    UnsupportedFileTypeError,
)
from ocr_engine.models.ollama_client import OllamaClient
from ocr_engine.utils.file_discovery import compute_output_path

logger = logging.getLogger(__name__)


class ProcessingPipeline:
    """Processes a single document through the full OCR pipeline.

    Steps:
      1. Classify the file type (image or PDF)
      2. Convert to image(s) (PDF pages rendered, images validated)
      3. Send each image to Ollama for OCR
      4. Collect results per page

    The pipeline does not write output — that is handled by the engine/writer
    layer, allowing the pipeline to remain testable in isolation.

    Args:
        config: Application configuration.
        client: Initialized Ollama client.
    """

    def __init__(self, config: AppConfig, client: OllamaClient) -> None:
        self._config = config
        self._client = client
        self._pdf_converter = PDFConverter(dpi=config.processing.dpi)
        self._image_preprocessor = ImagePreprocessor()

    def process(self, file_path: Path) -> OCRResult:
        """Run the full OCR pipeline on a single file.

        Args:
            file_path: Path to the input file.

        Returns:
            An OCRResult capturing the outcome.
        """
        start_time = time.monotonic()
        result = OCRResult(input_path=file_path)

        # Compute expected output path
        extension = ".md" if self._config.output.format == OutputFormat.MARKDOWN else ".txt"
        result.output_path = compute_output_path(
            file_path, self._config.output.directory, extension
        )

        # Check skip_existing
        if self._config.processing.skip_existing and result.output_path and result.output_path.is_file():
            result.status = ProcessingStatus.SKIPPED
            result.processing_time_seconds = time.monotonic() - start_time
            logger.info("Skipping '%s' — output already exists", file_path.name)
            return result

        try:
            images = self._convert_to_images(file_path)
        except FileProcessingError as exc:
            result.status = ProcessingStatus.FAILED
            result.error = str(exc)
            result.processing_time_seconds = time.monotonic() - start_time
            logger.error("Conversion failed for '%s': %s", file_path.name, exc)
            return result

        result.total_pages = len(images)
        mode = self._config.output.mode

        # Process each image/page
        for page_num, image_bytes in enumerate(images, start=1):
            page_result = self._process_page(page_num, image_bytes, mode)
            result.pages.append(page_result)
            if page_result.success:
                result.successful_pages += 1

        # Determine overall status
        if result.successful_pages == 0:
            result.status = ProcessingStatus.FAILED
            result.error = "All pages failed OCR processing"
        elif result.successful_pages < result.total_pages:
            result.status = ProcessingStatus.PARTIAL
        else:
            result.status = ProcessingStatus.SUCCESS

        result.processing_time_seconds = time.monotonic() - start_time
        logger.info(
            "Pipeline completed for '%s': %s (%d/%d pages, %.1fs)",
            file_path.name,
            result.status.value,
            result.successful_pages,
            result.total_pages,
            result.processing_time_seconds,
        )
        return result

    def _convert_to_images(self, file_path: Path) -> list[bytes]:
        """Convert the input file to a list of image byte arrays.

        Args:
            file_path: Path to the input file.

        Returns:
            List of PNG image byte arrays.

        Raises:
            UnsupportedFileTypeError: If the file type is not supported.
            FileProcessingError: If conversion fails.
        """
        suffix = file_path.suffix.lower()

        if suffix in SUPPORTED_PDF_EXTENSIONS:
            logger.debug("Using PDF converter for '%s'", file_path.name)
            return self._pdf_converter.convert(file_path)
        elif suffix in SUPPORTED_IMAGE_EXTENSIONS:
            logger.debug("Using image preprocessor for '%s'", file_path.name)
            return self._image_preprocessor.convert(file_path)
        else:
            raise UnsupportedFileTypeError(file_path)

    def _process_page(
        self,
        page_number: int,
        image_bytes: bytes,
        mode: OCRMode,
    ) -> PageResult:
        """Send a single page image to Ollama for OCR.

        Args:
            page_number: 1-based page number.
            image_bytes: PNG image bytes.
            mode: OCR mode for prompt selection.

        Returns:
            A PageResult with the extracted text or error.
        """
        try:
            text = self._client.process_image_bytes(image_bytes, mode)
            logger.debug("Page %d OCR complete: %d characters", page_number, len(text))
            return PageResult(page_number=page_number, text=text, success=True)
        except OCREngineError as exc:
            logger.error("Page %d OCR failed: %s", page_number, exc)
            return PageResult(
                page_number=page_number,
                text="",
                error=str(exc),
                success=False,
            )
        except Exception as exc:
            logger.error("Unexpected error on page %d: %s", page_number, exc)
            return PageResult(
                page_number=page_number,
                text="",
                error=f"Unexpected error: {exc}",
                success=False,
            )
