"""Custom exception hierarchy for the OCR Engine.

All application-specific exceptions inherit from OCREngineError, enabling
callers to catch the entire family with a single except clause while still
allowing fine-grained handling when needed.
"""

from __future__ import annotations

from pathlib import Path


class OCREngineError(Exception):
    """Base exception for all OCR Engine errors."""

    def __init__(self, message: str, *, details: str | None = None) -> None:
        self.details = details
        super().__init__(message)


# ---------------------------------------------------------------------------
# Configuration errors
# ---------------------------------------------------------------------------

class ConfigurationError(OCREngineError):
    """Raised when configuration is invalid or cannot be loaded."""


class ConfigFileNotFoundError(ConfigurationError):
    """Raised when a specified configuration file does not exist."""

    def __init__(self, path: Path) -> None:
        self.path = path
        super().__init__(f"Configuration file not found: {path}")


class ConfigValidationError(ConfigurationError):
    """Raised when configuration values fail validation."""


# ---------------------------------------------------------------------------
# Ollama / model errors
# ---------------------------------------------------------------------------

class OllamaError(OCREngineError):
    """Base exception for Ollama-related errors."""


class OllamaConnectionError(OllamaError):
    """Raised when the Ollama server cannot be reached."""

    def __init__(self, host: str, *, cause: Exception | None = None) -> None:
        self.host = host
        self.cause = cause
        detail = f" ({cause})" if cause else ""
        super().__init__(
            f"Cannot connect to Ollama at {host}{detail}",
            details="Ensure Ollama is running and the host URL is correct.",
        )


class OllamaModelError(OllamaError):
    """Raised when the requested model is not available."""

    def __init__(self, model: str) -> None:
        self.model = model
        super().__init__(
            f"Model '{model}' is not available in Ollama",
            details=f"Pull the model with: ollama pull {model}",
        )


class OllamaTimeoutError(OllamaError):
    """Raised when an Ollama request exceeds the configured timeout."""

    def __init__(self, timeout: float) -> None:
        self.timeout = timeout
        super().__init__(
            f"Ollama request timed out after {timeout:.0f}s",
            details="Consider increasing the timeout in your configuration.",
        )


class OllamaProcessingError(OllamaError):
    """Raised when Ollama returns an error during OCR processing."""


# ---------------------------------------------------------------------------
# File / conversion errors
# ---------------------------------------------------------------------------

class FileProcessingError(OCREngineError):
    """Base exception for file-related processing errors."""

    def __init__(self, path: Path, message: str, **kwargs: object) -> None:
        self.path = path
        super().__init__(f"{path}: {message}", **kwargs)  # type: ignore[arg-type]


class UnsupportedFileTypeError(FileProcessingError):
    """Raised when a file type is not supported for OCR."""

    def __init__(self, path: Path) -> None:
        super().__init__(path, f"Unsupported file type: {path.suffix}")


class FileNotFoundError_(FileProcessingError):
    """Raised when a specified input file does not exist."""

    def __init__(self, path: Path) -> None:
        super().__init__(path, "File not found")


class PDFConversionError(FileProcessingError):
    """Raised when a PDF cannot be converted to images."""


class ImageValidationError(FileProcessingError):
    """Raised when an image fails validation checks."""


# ---------------------------------------------------------------------------
# Output errors
# ---------------------------------------------------------------------------

class OutputError(OCREngineError):
    """Base exception for output-writing errors."""


class OutputWriteError(OutputError):
    """Raised when output cannot be written to disk."""

    def __init__(self, path: Path, *, cause: Exception | None = None) -> None:
        self.path = path
        self.cause = cause
        detail = f" ({cause})" if cause else ""
        super().__init__(f"Failed to write output to {path}{detail}")


# ---------------------------------------------------------------------------
# Pipeline / engine errors
# ---------------------------------------------------------------------------

class PipelineError(OCREngineError):
    """Raised when the processing pipeline encounters an unrecoverable error."""


class RetryExhaustedError(OCREngineError):
    """Raised when all retry attempts have been exhausted."""

    def __init__(self, attempts: int, *, last_error: Exception | None = None) -> None:
        self.attempts = attempts
        self.last_error = last_error
        detail = f" Last error: {last_error}" if last_error else ""
        super().__init__(f"All {attempts} retry attempts exhausted.{detail}")
