# CLAUDE.md - OCR Engine Project Guide

## Project Overview

Enterprise-grade Python CLI application that uses the locally installed `deepseek-ocr` model via Ollama to convert documents (images and PDFs) to text or markdown files. Supports single files, directories, concurrent processing, and configurable OCR modes.

## Tech Stack

- **Python 3.10+** with type annotations throughout
- **Ollama** for local vision model inference (deepseek-ocr)
- **Typer** for CLI framework with Rich integration
- **PyMuPDF (fitz)** for PDF page rendering
- **Pillow** for image validation and preprocessing
- **Pydantic** for configuration schema and validation
- **PyYAML** for configuration file parsing
- **pytest** for testing

## Project Structure

```
ocrapplication/
├── src/ocr_engine/           # Main package
│   ├── cli/                  # Typer CLI (app.py, callbacks.py, console.py)
│   ├── config/               # Pydantic config (schema.py, loader.py, defaults.py)
│   ├── core/                 # Engine, Pipeline, Result dataclasses
│   ├── converters/           # PDF→images, image validation
│   ├── models/               # Ollama client, prompt templates
│   ├── output/               # Text/Markdown writers, formatter
│   ├── utils/                # File discovery, logging, retry, concurrency
│   └── exceptions/           # Custom exception hierarchy
├── tests/                    # Test suite (144 unit tests)
│   ├── unit/                 # All modules tested with mocked Ollama
│   ├── integration/          # Tests requiring running Ollama
│   └── fixtures/             # Sample image and PDF files
├── docs/                     # Documentation
│   ├── architecture/         # Architecture overview
│   ├── configuration/        # Config reference
│   └── changelog/            # Version changelog
├── pyproject.toml            # Package configuration
├── config.yaml.example       # Config template
└── Makefile                  # Dev commands
```

## Key Commands

```bash
# Activate virtual environment
source .venv/bin/activate

# Run unit tests
python -m pytest tests/unit/ -v

# Run all tests excluding integration
python -m pytest tests/ -m "not integration"

# Run specific test file
python -m pytest tests/unit/test_pipeline.py -v

# CLI usage
ocr-engine --help
ocr-engine health
ocr-engine process <file-or-dir> [options]
ocr-engine config-show
```

## Architecture Notes

- **Configuration precedence**: CLI flags > env vars (OCR_ prefix) > YAML file > defaults
- **Retry strategy**: Exponential backoff (3 attempts, 5s/10s/20s delays) for Ollama API calls
- **Concurrency**: ThreadPoolExecutor for IO-bound Ollama requests
- **OCR prompts** (model-sensitive):
  - Markdown: `<|grounding|>Convert the document to markdown.`
  - Extract: `Free OCR.`
  - Table: `<|grounding|>Given the layout of the image.`

## Documentation References

- [Architecture Overview](docs/architecture/overview.md)
- [Configuration Reference](docs/configuration/config-reference.md)
- [Changelog](docs/changelog/CHANGELOG.md)
