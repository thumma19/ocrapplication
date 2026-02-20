"""Thread pool wrapper for concurrent document processing.

Uses ThreadPoolExecutor since the workload is IO-bound (waiting on
Ollama API responses). Provides structured result collection and
graceful shutdown.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import TypeVar

from ocr_engine.core.result import OCRResult, ProcessingStatus

logger = logging.getLogger(__name__)

T = TypeVar("T")


class ProcessingPool:
    """Thread pool wrapper for parallel document processing.

    Manages a ThreadPoolExecutor sized to the configured worker count,
    submits processing tasks, and collects results with proper error
    handling and progress tracking.

    Args:
        max_workers: Maximum number of concurrent worker threads.
    """

    def __init__(self, max_workers: int) -> None:
        self._max_workers = max_workers

    def process_files(
        self,
        files: list[Path],
        process_fn: Callable[[Path], OCRResult],
        *,
        progress_callback: Callable[[OCRResult, int, int], None] | None = None,
    ) -> list[OCRResult]:
        """Process a list of files concurrently.

        Args:
            files: List of file paths to process.
            process_fn: Function that processes a single file and returns an OCRResult.
            progress_callback: Optional callback invoked after each file completes.
                Receives (result, completed_count, total_count).

        Returns:
            List of OCRResult objects in the same order as the input files.
        """
        total = len(files)
        if total == 0:
            return []

        # For a single file, skip thread pool overhead
        if total == 1 or self._max_workers == 1:
            return self._process_sequential(files, process_fn, progress_callback, total)

        return self._process_parallel(files, process_fn, progress_callback, total)

    def _process_sequential(
        self,
        files: list[Path],
        process_fn: Callable[[Path], OCRResult],
        progress_callback: Callable[[OCRResult, int, int], None] | None,
        total: int,
    ) -> list[OCRResult]:
        """Process files sequentially (single thread)."""
        results: list[OCRResult] = []
        for idx, file_path in enumerate(files, start=1):
            try:
                result = process_fn(file_path)
            except Exception as exc:
                logger.error("Unhandled error processing '%s': %s", file_path, exc)
                result = OCRResult(
                    input_path=file_path,
                    status=ProcessingStatus.FAILED,
                    error=f"Unhandled error: {exc}",
                )
            results.append(result)
            if progress_callback:
                progress_callback(result, idx, total)
        return results

    def _process_parallel(
        self,
        files: list[Path],
        process_fn: Callable[[Path], OCRResult],
        progress_callback: Callable[[OCRResult, int, int], None] | None,
        total: int,
    ) -> list[OCRResult]:
        """Process files in parallel using a thread pool."""
        results_by_path: dict[Path, OCRResult] = {}
        completed_count = 0

        with ThreadPoolExecutor(
            max_workers=self._max_workers,
            thread_name_prefix="ocr-worker",
        ) as executor:
            future_to_path: dict[Future[OCRResult], Path] = {}
            for file_path in files:
                future = executor.submit(process_fn, file_path)
                future_to_path[future] = file_path

            for future in as_completed(future_to_path):
                file_path = future_to_path[future]
                completed_count += 1
                try:
                    result = future.result()
                except Exception as exc:
                    logger.error("Unhandled error processing '%s': %s", file_path, exc)
                    result = OCRResult(
                        input_path=file_path,
                        status=ProcessingStatus.FAILED,
                        error=f"Unhandled error: {exc}",
                    )
                results_by_path[file_path] = result
                if progress_callback:
                    progress_callback(result, completed_count, total)

        # Return results in original file order
        return [results_by_path[f] for f in files]
