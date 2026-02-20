# OCR Engine

Enterprise-grade document OCR application powered by deepseek-ocr via Ollama.

## Overview

OCR Engine is a Python CLI application that converts documents (images and PDFs) to text or markdown files using the locally installed `deepseek-ocr` model via Ollama. It supports single files, entire directories, concurrent processing, and produces high-quality OCR output with configurable formatting.

## Features

- **Multi-format input**: PNG, JPG, JPEG, TIFF, BMP, WebP images and PDF documents
- **Flexible output**: Plain text (`.txt`) or Markdown (`.md`) with YAML front-matter
- **Multiple OCR modes**: Extract (raw text), Markdown (structured), Table (layout-aware)
- **PDF processing**: High-quality page rendering via PyMuPDF at configurable DPI
- **Batch processing**: Process entire directories with optional recursive scanning
- **Concurrent execution**: ThreadPool-based parallel processing for IO-bound workloads
- **Enterprise retry logic**: Exponential backoff with configurable attempts and delays
- **Layered configuration**: YAML files + environment variables + CLI flags
- **Model warm-up**: Pre-loads the model on startup to avoid first-request timeouts
- **Rich CLI**: Progress bars, formatted tables, and color-coded status output

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com/) installed and running
- `deepseek-ocr` model pulled: `ollama pull deepseek-ocr`

## Installation

```bash
# Clone the repository
git clone <repository-url>
cd ocrapplication

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install the package
pip install -e .

# Install with development dependencies
pip install -e ".[dev]"
```

## Quick Start

```bash
# Verify Ollama connectivity
ocr-engine health

# Process a single image
ocr-engine process photo.png

# Process a PDF with high DPI
ocr-engine process document.pdf --dpi 600

# Process a directory concurrently
ocr-engine process ./documents/ -w 4 -o ./output/ --recursive

# Extract plain text instead of markdown
ocr-engine process invoice.jpg -f text

# Use table extraction mode
ocr-engine process spreadsheet.png -m table

# Show current configuration
ocr-engine config-show
```

## CLI Reference

### `ocr-engine process`

Process documents through the OCR pipeline.

| Option | Short | Description | Default |
|--------|-------|-------------|---------|
| `--output` | `-o` | Output directory | Same as input |
| `--format` | `-f` | Output format: `text` or `markdown` | `markdown` |
| `--mode` | `-m` | OCR mode: `extract`, `markdown`, `table` | `markdown` |
| `--dpi` | | PDF rendering DPI (72-1200) | `300` |
| `--workers` | `-w` | Concurrent worker threads (1-16) | `2` |
| `--config` | `-c` | Path to YAML config file | Auto-detected |
| `--skip-existing` | | Skip files with existing output | `false` |
| `--recursive` | `-r` | Scan directories recursively | `false` |
| `--verbose` | `-v` | Enable DEBUG logging | `false` |

### `ocr-engine health`

Check Ollama server connectivity and model availability.

### `ocr-engine config-show`

Display the current effective configuration after merging all sources.

## Configuration

Configuration is loaded from multiple sources with the following precedence (highest first):

1. **CLI flags** — command-line options
2. **Environment variables** — prefixed with `OCR_`, using `__` for nesting (e.g., `OCR_OLLAMA__HOST`)
3. **YAML config file** — `config.yaml` in the project root, `~/.config/ocr-engine/config.yaml`, or specified via `--config`
4. **Built-in defaults**

Copy `config.yaml.example` to `config.yaml` and customize as needed.

See [Configuration Reference](docs/configuration/config-reference.md) for full details.

## Architecture

```
src/ocr_engine/
├── cli/            # Typer CLI commands, console helpers, validation
├── config/         # Pydantic settings, YAML loader, defaults
├── core/           # Batch engine, per-file pipeline, result model
├── converters/     # PDF-to-image, image validation/preprocessing
├── models/         # Ollama API client, prompt templates
├── output/         # Text/Markdown writers, post-processing formatter
├── utils/          # File discovery, logging, retry, concurrency
└── exceptions/     # Custom exception hierarchy
```

See [Architecture Overview](docs/architecture/overview.md) for detailed documentation.

## Development

```bash
# Run unit tests
make test-unit

# Run all tests (excluding integration)
make test

# Run integration tests (requires Ollama)
make test-integration

# Lint
make lint

# Format
make format

# Type check
make typecheck
```

## Testing

- **Unit tests** (`tests/unit/`): All modules tested with mocked Ollama client
- **Integration tests** (`tests/integration/`): Requires a running Ollama instance with `deepseek-ocr` model

## License

MIT
