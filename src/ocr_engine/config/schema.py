"""Pydantic settings models for the OCR Engine configuration.

The configuration is layered: defaults < YAML file < environment variables < CLI flags.
Environment variables use the OCR_ prefix (e.g. OCR_OLLAMA__HOST for ollama.host).
"""

from __future__ import annotations

from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field, field_validator

from ocr_engine.config.defaults import (
    DEFAULT_DPI,
    DEFAULT_LOG_FORMAT,
    DEFAULT_LOG_LEVEL,
    DEFAULT_MAX_WORKERS,
    DEFAULT_OCR_MODE,
    DEFAULT_OLLAMA_HOST,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OLLAMA_TIMEOUT,
    DEFAULT_OLLAMA_WARMUP,
    DEFAULT_OUTPUT_FORMAT,
    DEFAULT_RECURSIVE,
    DEFAULT_RETRY_BACKOFF_MULTIPLIER,
    DEFAULT_RETRY_BASE_DELAY,
    DEFAULT_RETRY_MAX_ATTEMPTS,
    DEFAULT_RETRY_MAX_DELAY,
    DEFAULT_SKIP_EXISTING,
)


class OutputFormat(str, Enum):
    """Supported output file formats."""

    TEXT = "text"
    MARKDOWN = "markdown"


class OCRMode(str, Enum):
    """OCR processing modes controlling the prompt sent to the model."""

    EXTRACT = "extract"
    MARKDOWN = "markdown"
    TABLE = "table"


class LogFormat(str, Enum):
    """Logging output formats."""

    STRUCTURED = "structured"
    SIMPLE = "simple"


class OllamaConfig(BaseModel):
    """Ollama server connection settings."""

    host: str = Field(default=DEFAULT_OLLAMA_HOST, description="Ollama server URL")
    model: str = Field(default=DEFAULT_OLLAMA_MODEL, description="Vision model name")
    timeout: int = Field(default=DEFAULT_OLLAMA_TIMEOUT, ge=10, le=600, description="Request timeout in seconds")
    warmup: bool = Field(default=DEFAULT_OLLAMA_WARMUP, description="Pre-load model on startup")

    @field_validator("host")
    @classmethod
    def validate_host(cls, v: str) -> str:
        v = v.rstrip("/")
        if not v.startswith(("http://", "https://")):
            raise ValueError("Ollama host must start with http:// or https://")
        return v


class ProcessingConfig(BaseModel):
    """Document processing settings."""

    dpi: int = Field(default=DEFAULT_DPI, ge=72, le=1200, description="PDF rendering DPI")
    max_workers: int = Field(default=DEFAULT_MAX_WORKERS, ge=1, le=16, description="Concurrent worker threads")
    skip_existing: bool = Field(default=DEFAULT_SKIP_EXISTING, description="Skip already-processed files")
    recursive: bool = Field(default=DEFAULT_RECURSIVE, description="Scan directories recursively")


class OutputConfig(BaseModel):
    """Output file settings."""

    format: OutputFormat = Field(default=OutputFormat.MARKDOWN, description="Output file format")
    mode: OCRMode = Field(default=OCRMode.MARKDOWN, description="OCR processing mode")
    directory: Path | None = Field(default=None, description="Output directory (null = same as input)")


class RetryConfig(BaseModel):
    """Retry behaviour for transient failures."""

    max_attempts: int = Field(default=DEFAULT_RETRY_MAX_ATTEMPTS, ge=1, le=10, description="Maximum retry attempts")
    base_delay: float = Field(default=DEFAULT_RETRY_BASE_DELAY, ge=0.1, le=30.0, description="Initial delay in seconds")
    backoff_multiplier: float = Field(
        default=DEFAULT_RETRY_BACKOFF_MULTIPLIER, ge=1.0, le=5.0, description="Exponential backoff multiplier"
    )
    max_delay: float = Field(default=DEFAULT_RETRY_MAX_DELAY, ge=1.0, le=300.0, description="Maximum delay in seconds")


class LoggingConfig(BaseModel):
    """Logging settings."""

    level: str = Field(default=DEFAULT_LOG_LEVEL, description="Log level")
    format: LogFormat = Field(default=LogFormat.STRUCTURED, description="Log format")
    file: Path | None = Field(default=None, description="Log file path (null = stderr only)")

    @field_validator("level")
    @classmethod
    def validate_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        v = v.upper()
        if v not in allowed:
            raise ValueError(f"Log level must be one of {allowed}")
        return v


class AppConfig(BaseModel):
    """Top-level application configuration composed of subsections."""

    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    processing: ProcessingConfig = Field(default_factory=ProcessingConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    retry: RetryConfig = Field(default_factory=RetryConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
