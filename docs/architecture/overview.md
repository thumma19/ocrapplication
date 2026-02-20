# Architecture Overview

## System Architecture

The OCR Engine follows a layered architecture pattern with clear separation of concerns. Each layer communicates through well-defined interfaces, enabling testability and maintainability.

```
┌─────────────────────────────────────────────────┐
│                  CLI Layer                       │
│   Typer commands, console helpers, callbacks     │
├─────────────────────────────────────────────────┤
│               Configuration Layer                │
│   Pydantic schemas, YAML loader, defaults        │
├─────────────────────────────────────────────────┤
│                 Core Layer                       │
│   Engine (batch), Pipeline (per-file), Results   │
├────────────────┬────────────────┬───────────────┤
│  Converters    │   Models       │    Output      │
│  PDF → Images  │  Ollama Client │  Writers       │
│  Image Preproc │  Prompts       │  Formatter     │
├────────────────┴────────────────┴───────────────┤
│               Utilities Layer                    │
│   File discovery, Logging, Retry, Concurrency    │
├─────────────────────────────────────────────────┤
│             Exception Hierarchy                  │
│   Typed exceptions for all failure modes         │
└─────────────────────────────────────────────────┘
```

## Module Descriptions

### `cli/` - Command Line Interface
- **app.py**: Typer application with `process`, `health`, and `config-show` commands
- **callbacks.py**: Input validation functions for CLI arguments
- **console.py**: Rich console helpers for progress bars, tables, and status output

### `config/` - Configuration Management
- **schema.py**: Pydantic models defining the configuration structure with validation
- **loader.py**: Multi-source configuration loader (YAML + env vars + CLI flags)
- **defaults.py**: Default constants and supported file extensions

### `core/` - Processing Core
- **engine.py**: Batch orchestrator coordinating discovery, warm-up, processing, and output
- **pipeline.py**: Per-file pipeline: classify → convert → OCR → collect results
- **result.py**: Data models for page-level and document-level OCR results

### `converters/` - Document Converters
- **base.py**: Abstract base class defining the converter interface
- **pdf_converter.py**: PDF → PNG image conversion using PyMuPDF
- **image_preprocessor.py**: Image validation and RGB normalization

### `models/` - AI Model Integration
- **ollama_client.py**: Ollama API wrapper with health checking, warm-up, and retry
- **prompts.py**: Mode-specific prompt templates for deepseek-ocr

### `output/` - Output Writers
- **base.py**: Abstract base class for output writers
- **text_writer.py**: Plain text output writer
- **markdown_writer.py**: Markdown writer with YAML front-matter metadata
- **formatter.py**: Post-processing text cleanup and normalization

### `utils/` - Shared Utilities
- **file_discovery.py**: File scanning and filtering by extension
- **logging_config.py**: Structured logging setup with file and console handlers
- **retry.py**: Exponential backoff retry decorator and function
- **concurrency.py**: ThreadPoolExecutor wrapper for parallel processing

### `exceptions/` - Error Handling
- **errors.py**: Custom exception hierarchy rooted at `OCREngineError`

## Data Flow

```
Input Path
    │
    ▼
File Discovery ──→ [file1.png, file2.pdf, ...]
    │
    ▼
Engine (orchestrator)
    │
    ├──→ Ollama Health Check
    ├──→ Model Warm-up
    │
    ▼
Thread Pool
    │
    ├──→ Pipeline (file1.png)
    │       ├──→ ImagePreprocessor.convert() → [PNG bytes]
    │       ├──→ OllamaClient.process_image_bytes() → "text"
    │       └──→ OCRResult
    │
    ├──→ Pipeline (file2.pdf)
    │       ├──→ PDFConverter.convert() → [page1 PNG, page2 PNG, ...]
    │       ├──→ OllamaClient.process_image_bytes() × N pages → ["text1", "text2"]
    │       └──→ OCRResult
    │
    ▼
Writer (TextWriter | MarkdownWriter)
    │
    ├──→ Formatter cleanup
    └──→ Write to disk

    ▼
BatchResult (aggregated stats)
```

## Configuration Precedence

```
CLI Flags  >  Environment Variables  >  YAML Config File  >  Built-in Defaults
(highest)                                                      (lowest)
```

## Retry Strategy

The first Ollama request may fail while the model is being loaded into GPU memory. The retry mechanism uses exponential backoff:

- **Attempt 1**: Immediate
- **Attempt 2**: Wait 5s (base_delay)
- **Attempt 3**: Wait 10s (base_delay × backoff_multiplier)

The maximum delay is capped at `max_delay` (default 60s).

## Concurrency Model

Processing is IO-bound (waiting on Ollama responses), so the application uses `ThreadPoolExecutor` rather than multiprocessing. The default worker count is 2, configurable up to 16.

Results are collected in the original file order regardless of completion order.
