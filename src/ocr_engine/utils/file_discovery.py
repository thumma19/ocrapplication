"""File discovery utilities for locating supported documents.

Provides functions to find all OCR-processable files (images and PDFs)
in a given path, supporting both single files and directories with
optional recursive scanning.
"""

from __future__ import annotations

import logging
from pathlib import Path

from ocr_engine.config.defaults import SUPPORTED_EXTENSIONS
from ocr_engine.exceptions.errors import FileNotFoundError_, UnsupportedFileTypeError

logger = logging.getLogger(__name__)


def is_supported_file(path: Path) -> bool:
    """Check whether a file has a supported extension.

    Args:
        path: Path to check.

    Returns:
        True if the file extension is supported for OCR.
    """
    return path.suffix.lower() in SUPPORTED_EXTENSIONS


def discover_files(
    input_path: Path,
    *,
    recursive: bool = False,
) -> list[Path]:
    """Discover all supported files from the given input path.

    If *input_path* is a file, validates its type and returns it in a list.
    If *input_path* is a directory, scans for all supported files, optionally
    recursing into subdirectories.

    Files are returned sorted by name for deterministic processing order.

    Args:
        input_path: A file or directory path.
        recursive: If True and input_path is a directory, scan subdirectories.

    Returns:
        Sorted list of Path objects for supported files.

    Raises:
        FileNotFoundError_: If the input path does not exist.
        UnsupportedFileTypeError: If a single file has an unsupported extension.
    """
    if not input_path.exists():
        raise FileNotFoundError_(input_path)

    if input_path.is_file():
        if not is_supported_file(input_path):
            raise UnsupportedFileTypeError(input_path)
        return [input_path]

    if not input_path.is_dir():
        raise FileNotFoundError_(input_path)

    pattern = "**/*" if recursive else "*"
    files = sorted(
        f
        for f in input_path.glob(pattern)
        if f.is_file() and is_supported_file(f)
    )

    logger.info(
        "Discovered %d supported file(s) in '%s' (recursive=%s)",
        len(files),
        input_path,
        recursive,
    )

    if not files:
        logger.warning("No supported files found in '%s'", input_path)

    return files


def compute_output_path(
    input_path: Path,
    output_dir: Path | None,
    extension: str,
) -> Path:
    """Compute the output file path for a given input file.

    If *output_dir* is provided, the output file is placed there with the
    same stem as the input. Otherwise, the output is written alongside
    the input file.

    Args:
        input_path: The input file being processed.
        output_dir: Optional directory for output files.
        extension: The output file extension (e.g., ".md", ".txt").

    Returns:
        The computed output file path.
    """
    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir / f"{input_path.stem}{extension}"
    return input_path.with_suffix(extension)
