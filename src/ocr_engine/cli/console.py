"""Rich console helpers for formatted CLI output.

Provides reusable display functions for progress bars, status tables,
result summaries, and error panels used by the CLI commands.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table

if TYPE_CHECKING:
    from ocr_engine.config.schema import AppConfig
    from ocr_engine.core.engine import BatchResult
    from ocr_engine.core.result import OCRResult, ProcessingStatus

console = Console()
error_console = Console(stderr=True)


def print_banner() -> None:
    """Print the application banner."""
    console.print(
        Panel(
            "[bold blue]OCR Engine[/bold blue] — Enterprise Document OCR\n"
            "[dim]Powered by deepseek-ocr via Ollama[/dim]",
            border_style="blue",
        )
    )


def print_error(message: str, *, details: str | None = None) -> None:
    """Print a formatted error message."""
    error_console.print(f"[bold red]Error:[/bold red] {message}")
    if details:
        error_console.print(f"[dim]{details}[/dim]")


def print_success(message: str) -> None:
    """Print a success message."""
    console.print(f"[bold green]Success:[/bold green] {message}")


def print_warning(message: str) -> None:
    """Print a warning message."""
    console.print(f"[bold yellow]Warning:[/bold yellow] {message}")


def print_info(message: str) -> None:
    """Print an informational message."""
    console.print(f"[bold blue]Info:[/bold blue] {message}")


def create_progress() -> Progress:
    """Create a Rich progress bar configured for file processing."""
    return Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        MofNCompleteColumn(),
        TimeElapsedColumn(),
        console=console,
    )


def print_health_status(health: dict[str, object]) -> None:
    """Print Ollama health check results as a formatted table."""
    table = Table(title="Ollama Health Check", border_style="blue")
    table.add_column("Property", style="cyan")
    table.add_column("Value")

    server_ok = health.get("server_reachable", False)
    model_ok = health.get("model_available", False)

    table.add_row("Host", str(health.get("host", "unknown")))
    table.add_row("Model", str(health.get("model", "unknown")))
    table.add_row(
        "Server Reachable",
        "[green]Yes[/green]" if server_ok else "[red]No[/red]",
    )
    table.add_row(
        "Model Available",
        "[green]Yes[/green]" if model_ok else "[red]No[/red]",
    )

    if not model_ok and "available_models" in health:
        models = health["available_models"]
        if models:
            table.add_row("Available Models", ", ".join(str(m) for m in models))  # type: ignore[union-attr]
        else:
            table.add_row("Available Models", "[dim]none[/dim]")

    console.print(table)


def print_config(config: AppConfig) -> None:
    """Print the current configuration as a formatted table."""
    table = Table(title="Current Configuration", border_style="blue")
    table.add_column("Section", style="cyan")
    table.add_column("Setting", style="white")
    table.add_column("Value")

    # Ollama
    table.add_row("ollama", "host", config.ollama.host)
    table.add_row("", "model", config.ollama.model)
    table.add_row("", "timeout", f"{config.ollama.timeout}s")
    table.add_row("", "warmup", str(config.ollama.warmup))

    # Processing
    table.add_row("processing", "dpi", str(config.processing.dpi))
    table.add_row("", "max_workers", str(config.processing.max_workers))
    table.add_row("", "skip_existing", str(config.processing.skip_existing))
    table.add_row("", "recursive", str(config.processing.recursive))

    # Output
    table.add_row("output", "format", config.output.format.value)
    table.add_row("", "mode", config.output.mode.value)
    table.add_row("", "directory", str(config.output.directory or "[dim]same as input[/dim]"))

    # Retry
    table.add_row("retry", "max_attempts", str(config.retry.max_attempts))
    table.add_row("", "base_delay", f"{config.retry.base_delay}s")
    table.add_row("", "backoff_multiplier", str(config.retry.backoff_multiplier))

    console.print(table)


def print_batch_summary(batch: BatchResult) -> None:
    """Print a summary table for a batch processing run."""
    table = Table(title="Processing Summary", border_style="blue")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", justify="right")

    table.add_row("Total Files", str(batch.total_files))
    table.add_row(
        "Successful",
        f"[green]{batch.successful}[/green]" if batch.successful else "0",
    )
    if batch.partial:
        table.add_row("Partial", f"[yellow]{batch.partial}[/yellow]")
    if batch.failed:
        table.add_row("Failed", f"[red]{batch.failed}[/red]")
    if batch.skipped:
        table.add_row("Skipped", f"[dim]{batch.skipped}[/dim]")
    table.add_row("Total Time", f"{batch.total_time_seconds:.1f}s")

    console.print(table)

    # Print per-file details if there were any issues
    if batch.failed or batch.partial:
        console.print()
        detail_table = Table(title="File Details", border_style="yellow")
        detail_table.add_column("File", style="white")
        detail_table.add_column("Status")
        detail_table.add_column("Details")

        for result in batch.results:
            if result.status in (ProcessingStatus.FAILED, ProcessingStatus.PARTIAL):
                status_style = "red" if result.status == ProcessingStatus.FAILED else "yellow"
                detail_table.add_row(
                    result.input_path.name,
                    f"[{status_style}]{result.status.value}[/{status_style}]",
                    result.error or "",
                )

        console.print(detail_table)


def print_file_result(result: OCRResult, completed: int, total: int) -> None:
    """Print a single file result line during processing."""
    from ocr_engine.core.result import ProcessingStatus

    status_map = {
        ProcessingStatus.SUCCESS: "[green]OK[/green]",
        ProcessingStatus.PARTIAL: "[yellow]PARTIAL[/yellow]",
        ProcessingStatus.FAILED: "[red]FAILED[/red]",
        ProcessingStatus.SKIPPED: "[dim]SKIPPED[/dim]",
    }
    status = status_map.get(result.status, result.status.value)
    console.print(
        f"  [{completed}/{total}] {status} {result.input_path.name}"
        f" ({result.processing_time_seconds:.1f}s)"
    )
