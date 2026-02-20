"""CLI argument validation callbacks for Typer.

Provides validation functions used as Typer callbacks to ensure
command-line arguments are valid before processing begins.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer


def validate_input_path(value: Path) -> Path:
    """Validate that the input path exists.

    Args:
        value: The input file or directory path.

    Returns:
        The validated path.

    Raises:
        typer.BadParameter: If the path does not exist.
    """
    if not value.exists():
        raise typer.BadParameter(f"Path does not exist: {value}")
    return value


def validate_output_dir(value: Optional[Path]) -> Optional[Path]:
    """Validate and optionally create the output directory.

    Args:
        value: The output directory path, or None.

    Returns:
        The validated path or None.
    """
    if value is None:
        return None
    # Don't create yet — just validate the parent is accessible
    if value.exists() and not value.is_dir():
        raise typer.BadParameter(f"Output path exists but is not a directory: {value}")
    return value


def validate_dpi(value: Optional[int]) -> Optional[int]:
    """Validate the DPI value is within acceptable range.

    Args:
        value: The DPI value, or None if not provided.

    Returns:
        The validated DPI value or None.

    Raises:
        typer.BadParameter: If DPI is out of range.
    """
    if value is None:
        return None
    if value < 72 or value > 1200:
        raise typer.BadParameter(f"DPI must be between 72 and 1200, got {value}")
    return value


def validate_workers(value: Optional[int]) -> Optional[int]:
    """Validate the worker count is within acceptable range.

    Args:
        value: The worker count, or None if not provided.

    Returns:
        The validated worker count or None.

    Raises:
        typer.BadParameter: If the worker count is out of range.
    """
    if value is None:
        return None
    if value < 1 or value > 16:
        raise typer.BadParameter(f"Workers must be between 1 and 16, got {value}")
    return value
