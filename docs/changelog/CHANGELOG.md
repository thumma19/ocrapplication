# Changelog

All notable changes to the OCR Engine project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-02-19

### Added
- Initial release of the OCR Engine
- CLI application with `process`, `health`, and `config-show` commands
- Support for image formats: PNG, JPG, JPEG, TIFF, BMP, WebP
- Support for PDF documents with configurable DPI rendering
- Ollama integration via `ollama.Client.chat()` with vision model support
- Three OCR modes: extract (raw text), markdown (structured), table (layout-aware)
- Markdown output with YAML front-matter metadata
- Plain text output format
- Layered configuration: YAML file + environment variables + CLI flags
- Pydantic-based configuration validation
- Exponential backoff retry logic for transient Ollama failures
- Concurrent file processing via ThreadPoolExecutor
- Model warm-up on startup to avoid first-request timeouts
- Rich CLI output with progress bars, tables, and color-coded status
- Post-processing text cleanup and normalization
- Comprehensive unit test suite (144 tests)
- Integration test suite for Ollama connectivity
- Full documentation: architecture overview, configuration reference, changelog
