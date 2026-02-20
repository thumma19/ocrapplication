"""Typer CLI application for the OCR Engine.

Defines the main commands: process, health, and config-show.
Handles configuration loading, argument merging, and error reporting.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Annotated, Optional

import typer

from ocr_engine import __version__
from ocr_engine.cli.callbacks import (
    validate_dpi,
    validate_input_path,
    validate_output_dir,
    validate_workers,
)
from ocr_engine.cli.console import (
    console,
    print_banner,
    print_batch_summary,
    print_config,
    print_error,
    print_file_result,
    print_health_status,
    print_info,
    print_success,
    print_warning,
)
from ocr_engine.config.loader import load_config
from ocr_engine.config.schema import OCRMode, OutputFormat
from ocr_engine.exceptions.errors import (
    ConfigurationError,
    OCREngineError,
    OllamaConnectionError,
    OllamaModelError,
)
from ocr_engine.utils.logging_config import configure_logging

app = typer.Typer(
    name="ocr-engine",
    help="Enterprise-grade OCR engine powered by deepseek-ocr via Ollama.",
    no_args_is_help=True,
    rich_markup_mode="rich",
)


def _version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        console.print(f"ocr-engine v{__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        Optional[bool],
        typer.Option("--version", "-V", callback=_version_callback, is_eager=True, help="Show version and exit."),
    ] = None,
) -> None:
    """OCR Engine — Enterprise Document OCR."""


@app.command()
def process(
    input_path: Annotated[
        Path,
        typer.Argument(
            help="File or directory to process.",
            callback=validate_input_path,
        ),
    ],
    output: Annotated[
        Optional[Path],
        typer.Option("--output", "-o", help="Output directory.", callback=validate_output_dir),
    ] = None,
    format_: Annotated[
        Optional[str],
        typer.Option("--format", "-f", help="Output format: text or markdown."),
    ] = None,
    mode: Annotated[
        Optional[str],
        typer.Option("--mode", "-m", help="OCR mode: extract, markdown, or table."),
    ] = None,
    dpi: Annotated[
        Optional[int],
        typer.Option("--dpi", help="PDF rendering DPI (72-1200).", callback=validate_dpi),
    ] = None,
    workers: Annotated[
        Optional[int],
        typer.Option("--workers", "-w", help="Concurrent worker threads (1-16).", callback=validate_workers),
    ] = None,
    config_path: Annotated[
        Optional[Path],
        typer.Option("--config", "-c", help="Path to YAML config file."),
    ] = None,
    skip_existing: Annotated[
        Optional[bool],
        typer.Option("--skip-existing", help="Skip files that already have output."),
    ] = None,
    recursive: Annotated[
        Optional[bool],
        typer.Option("--recursive", "-r", help="Scan directories recursively."),
    ] = None,
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="Enable verbose (DEBUG) logging."),
    ] = False,
) -> None:
    """Process documents through the OCR pipeline."""
    print_banner()

    # Build CLI overrides dict
    cli_overrides: dict[str, object] = {}

    if output is not None:
        cli_overrides.setdefault("output", {})["directory"] = str(output)  # type: ignore[union-attr]
    if format_ is not None:
        try:
            OutputFormat(format_)
        except ValueError:
            print_error(f"Invalid format '{format_}'. Must be 'text' or 'markdown'.")
            raise typer.Exit(1)
        cli_overrides.setdefault("output", {})["format"] = format_  # type: ignore[union-attr]
    if mode is not None:
        try:
            OCRMode(mode)
        except ValueError:
            print_error(f"Invalid mode '{mode}'. Must be 'extract', 'markdown', or 'table'.")
            raise typer.Exit(1)
        cli_overrides.setdefault("output", {})["mode"] = mode  # type: ignore[union-attr]
    if dpi is not None:
        cli_overrides.setdefault("processing", {})["dpi"] = dpi  # type: ignore[union-attr]
    if workers is not None:
        cli_overrides.setdefault("processing", {})["max_workers"] = workers  # type: ignore[union-attr]
    if skip_existing is not None:
        cli_overrides.setdefault("processing", {})["skip_existing"] = skip_existing  # type: ignore[union-attr]
    if recursive is not None:
        cli_overrides.setdefault("processing", {})["recursive"] = recursive  # type: ignore[union-attr]
    if verbose:
        cli_overrides.setdefault("logging", {})["level"] = "DEBUG"  # type: ignore[union-attr]

    # Load configuration
    try:
        config = load_config(config_path=config_path, cli_overrides=cli_overrides)
    except ConfigurationError as exc:
        print_error(str(exc), details=exc.details)
        raise typer.Exit(1)

    # Configure logging
    configure_logging(config.logging)

    # Run the engine
    try:
        from ocr_engine.core.engine import OCREngine

        engine = OCREngine(config, progress_callback=print_file_result)
        batch = engine.run(input_path)
    except OllamaConnectionError as exc:
        print_error(str(exc), details=exc.details)
        raise typer.Exit(2)
    except OllamaModelError as exc:
        print_error(str(exc), details=exc.details)
        raise typer.Exit(2)
    except OCREngineError as exc:
        print_error(str(exc), details=exc.details)
        raise typer.Exit(1)

    # Print summary
    console.print()
    print_batch_summary(batch)

    if batch.total_files == 0:
        print_warning("No supported files found to process.")
        raise typer.Exit(0)

    if batch.all_succeeded:
        print_success(
            f"All {batch.successful} file(s) processed successfully "
            f"in {batch.total_time_seconds:.1f}s"
        )
    elif batch.failed == batch.total_files:
        print_error(f"All {batch.total_files} file(s) failed.")
        raise typer.Exit(1)
    else:
        print_warning(
            f"{batch.successful} succeeded, {batch.partial} partial, "
            f"{batch.failed} failed, {batch.skipped} skipped"
        )
        if batch.failed > 0:
            raise typer.Exit(1)


@app.command()
def health(
    config_path: Annotated[
        Optional[Path],
        typer.Option("--config", "-c", help="Path to YAML config file."),
    ] = None,
) -> None:
    """Check Ollama server connectivity and model availability."""
    try:
        config = load_config(config_path=config_path)
    except ConfigurationError as exc:
        print_error(str(exc), details=exc.details)
        raise typer.Exit(1)

    configure_logging(config.logging)

    from ocr_engine.models.ollama_client import OllamaClient

    client = OllamaClient(config)

    try:
        health_status = client.check_health()
    except OllamaConnectionError as exc:
        print_error(str(exc), details=exc.details)
        print_health_status(
            {
                "host": config.ollama.host,
                "model": config.ollama.model,
                "server_reachable": False,
                "model_available": False,
            }
        )
        raise typer.Exit(2)

    print_health_status(health_status)

    if health_status["model_available"]:
        print_success("Ollama is healthy and model is available.")
    else:
        print_warning(
            f"Ollama server is reachable but model '{config.ollama.model}' is not available. "
            f"Run: ollama pull {config.ollama.model}"
        )
        raise typer.Exit(1)


@app.command(name="config-show")
def config_show(
    config_path: Annotated[
        Optional[Path],
        typer.Option("--config", "-c", help="Path to YAML config file."),
    ] = None,
) -> None:
    """Display the current effective configuration."""
    try:
        config = load_config(config_path=config_path)
    except ConfigurationError as exc:
        print_error(str(exc), details=exc.details)
        raise typer.Exit(1)

    print_config(config)


if __name__ == "__main__":
    app()
