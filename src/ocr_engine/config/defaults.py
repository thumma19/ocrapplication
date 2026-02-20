"""Default constants for the OCR Engine configuration.

These values serve as fallbacks when neither YAML config, environment variables,
nor CLI flags provide a value.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Ollama defaults
# ---------------------------------------------------------------------------
DEFAULT_OLLAMA_HOST: str = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL: str = "deepseek-ocr"
DEFAULT_OLLAMA_TIMEOUT: int = 120
DEFAULT_OLLAMA_WARMUP: bool = True

# ---------------------------------------------------------------------------
# Processing defaults
# ---------------------------------------------------------------------------
DEFAULT_DPI: int = 300
DEFAULT_MAX_WORKERS: int = 2
DEFAULT_SKIP_EXISTING: bool = False
DEFAULT_RECURSIVE: bool = False

# ---------------------------------------------------------------------------
# Output defaults
# ---------------------------------------------------------------------------
DEFAULT_OUTPUT_FORMAT: str = "markdown"
DEFAULT_OCR_MODE: str = "markdown"

# ---------------------------------------------------------------------------
# Retry defaults
# ---------------------------------------------------------------------------
DEFAULT_RETRY_MAX_ATTEMPTS: int = 3
DEFAULT_RETRY_BASE_DELAY: float = 5.0
DEFAULT_RETRY_BACKOFF_MULTIPLIER: float = 2.0
DEFAULT_RETRY_MAX_DELAY: float = 60.0

# ---------------------------------------------------------------------------
# Logging defaults
# ---------------------------------------------------------------------------
DEFAULT_LOG_LEVEL: str = "INFO"
DEFAULT_LOG_FORMAT: str = "structured"

# ---------------------------------------------------------------------------
# Supported file extensions
# ---------------------------------------------------------------------------
SUPPORTED_IMAGE_EXTENSIONS: frozenset[str] = frozenset({
    ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp",
})
SUPPORTED_PDF_EXTENSIONS: frozenset[str] = frozenset({".pdf"})
SUPPORTED_EXTENSIONS: frozenset[str] = SUPPORTED_IMAGE_EXTENSIONS | SUPPORTED_PDF_EXTENSIONS

# ---------------------------------------------------------------------------
# Image constraints
# ---------------------------------------------------------------------------
MAX_IMAGE_PIXELS: int = 178_956_970  # Pillow default decompression-bomb limit
MIN_IMAGE_DIMENSION: int = 10        # pixels – anything smaller is likely garbage
