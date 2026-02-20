"""Unit tests for the concurrency utility."""

from __future__ import annotations

from pathlib import Path

import pytest

from ocr_engine.core.result import OCRResult, ProcessingStatus
from ocr_engine.utils.concurrency import ProcessingPool


def _make_processor(delay: float = 0):
    """Create a simple processor function for testing."""
    import time

    def process(path: Path) -> OCRResult:
        time.sleep(delay)
        return OCRResult(
            input_path=path,
            status=ProcessingStatus.SUCCESS,
            total_pages=1,
            successful_pages=1,
        )

    return process


class TestProcessingPool:
    """Tests for the ProcessingPool."""

    def test_empty_file_list(self) -> None:
        pool = ProcessingPool(max_workers=2)
        results = pool.process_files([], _make_processor())
        assert results == []

    def test_single_file_sequential(self, tmp_path: Path) -> None:
        file = tmp_path / "test.png"
        file.touch()
        pool = ProcessingPool(max_workers=1)
        results = pool.process_files([file], _make_processor())
        assert len(results) == 1
        assert results[0].status == ProcessingStatus.SUCCESS

    def test_multiple_files_parallel(self, tmp_path: Path) -> None:
        files = []
        for i in range(4):
            f = tmp_path / f"test_{i}.png"
            f.touch()
            files.append(f)

        pool = ProcessingPool(max_workers=2)
        results = pool.process_files(files, _make_processor())
        assert len(results) == 4
        assert all(r.status == ProcessingStatus.SUCCESS for r in results)

    def test_preserves_file_order(self, tmp_path: Path) -> None:
        files = []
        for name in ["a.png", "b.png", "c.png"]:
            f = tmp_path / name
            f.touch()
            files.append(f)

        pool = ProcessingPool(max_workers=2)
        results = pool.process_files(files, _make_processor())
        result_names = [r.input_path.name for r in results]
        assert result_names == ["a.png", "b.png", "c.png"]

    def test_handles_exception_in_processor(self, tmp_path: Path) -> None:
        file = tmp_path / "test.png"
        file.touch()

        def failing_processor(path: Path) -> OCRResult:
            raise RuntimeError("processor crashed")

        pool = ProcessingPool(max_workers=1)
        results = pool.process_files([file], failing_processor)
        assert len(results) == 1
        assert results[0].status == ProcessingStatus.FAILED
        assert "Unhandled error" in (results[0].error or "")

    def test_progress_callback_called(self, tmp_path: Path) -> None:
        files = []
        for i in range(3):
            f = tmp_path / f"test_{i}.png"
            f.touch()
            files.append(f)

        callback_calls: list[tuple[int, int]] = []

        def callback(result: OCRResult, completed: int, total: int) -> None:
            callback_calls.append((completed, total))

        pool = ProcessingPool(max_workers=1)
        pool.process_files(files, _make_processor(), progress_callback=callback)
        assert len(callback_calls) == 3
        assert callback_calls[-1] == (3, 3)
