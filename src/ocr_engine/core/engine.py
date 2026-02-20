"""Batch orchestrator for the OCR processing engine.

Coordinates file discovery, model warm-up, concurrent processing,
output writing, and result aggregation into a single cohesive workflow.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from ocr_engine.config.schema import AppConfig, OutputFormat
from ocr_engine.core.pipeline import ProcessingPipeline
from ocr_engine.core.result import OCRResult, ProcessingStatus
from ocr_engine.models.ollama_client import OllamaClient
from ocr_engine.output.base import BaseWriter
from ocr_engine.output.markdown_writer import MarkdownWriter
from ocr_engine.output.text_writer import TextWriter
from ocr_engine.utils.concurrency import ProcessingPool
from ocr_engine.utils.file_discovery import discover_files

logger = logging.getLogger(__name__)


@dataclass
class BatchResult:
    """Aggregated result for a batch processing run.

    Attributes:
        results: Per-file OCR results.
        total_files: Number of files attempted.
        successful: Count of fully successful files.
        partial: Count of partially successful files.
        failed: Count of failed files.
        skipped: Count of skipped files.
        total_time_seconds: Wall-clock time for the entire batch.
    """

    results: list[OCRResult] = field(default_factory=list)
    total_files: int = 0
    successful: int = 0
    partial: int = 0
    failed: int = 0
    skipped: int = 0
    total_time_seconds: float = 0.0

    def add(self, result: OCRResult) -> None:
        """Register a result and update counters."""
        self.results.append(result)
        match result.status:
            case ProcessingStatus.SUCCESS:
                self.successful += 1
            case ProcessingStatus.PARTIAL:
                self.partial += 1
            case ProcessingStatus.FAILED:
                self.failed += 1
            case ProcessingStatus.SKIPPED:
                self.skipped += 1

    @property
    def all_succeeded(self) -> bool:
        return self.failed == 0 and self.partial == 0


class OCREngine:
    """Main entry point for batch OCR processing.

    Orchestrates the full workflow:
      1. Discover files from the input path
      2. Initialize Ollama client and verify connectivity
      3. Optionally warm up the model
      4. Process files concurrently via the pipeline
      5. Write output files
      6. Aggregate and return batch results

    Args:
        config: Application configuration.
        progress_callback: Optional callback for progress reporting.
            Receives (result, completed_count, total_count).
    """

    def __init__(
        self,
        config: AppConfig,
        *,
        progress_callback: Callable[[OCRResult, int, int], None] | None = None,
    ) -> None:
        self._config = config
        self._progress_callback = progress_callback
        self._client = OllamaClient(config)
        self._pipeline = ProcessingPipeline(config, self._client)
        self._writer = self._create_writer()
        self._pool = ProcessingPool(config.processing.max_workers)

    def _create_writer(self) -> BaseWriter:
        """Create the appropriate output writer based on configuration."""
        if self._config.output.format == OutputFormat.TEXT:
            return TextWriter()
        return MarkdownWriter(ocr_mode=self._config.output.mode.value)

    def run(self, input_path: Path) -> BatchResult:
        """Execute the full batch processing workflow.

        Args:
            input_path: Path to a file or directory to process.

        Returns:
            A BatchResult summarizing the processing outcome.
        """
        batch_start = time.monotonic()
        batch = BatchResult()

        # Step 1: Discover files
        files = discover_files(
            input_path,
            recursive=self._config.processing.recursive,
        )
        batch.total_files = len(files)

        if not files:
            logger.warning("No files to process")
            batch.total_time_seconds = time.monotonic() - batch_start
            return batch

        logger.info("Processing %d file(s) with %d worker(s)", len(files), self._config.processing.max_workers)

        # Step 2: Verify Ollama connectivity
        self._client.ensure_model_available()

        # Step 3: Warm up model
        if self._config.ollama.warmup:
            self._client.warmup()

        # Step 4: Process files
        def _process_and_write(file_path: Path) -> OCRResult:
            result = self._pipeline.process(file_path)
            if result.status in (ProcessingStatus.SUCCESS, ProcessingStatus.PARTIAL):
                if result.output_path is not None:
                    self._writer.write(result, result.output_path)
            return result

        results = self._pool.process_files(
            files,
            _process_and_write,
            progress_callback=self._progress_callback,
        )

        # Step 5: Aggregate results
        for result in results:
            batch.add(result)

        batch.total_time_seconds = time.monotonic() - batch_start
        logger.info(
            "Batch complete: %d/%d succeeded, %d partial, %d failed, %d skipped (%.1fs)",
            batch.successful,
            batch.total_files,
            batch.partial,
            batch.failed,
            batch.skipped,
            batch.total_time_seconds,
        )

        return batch
