# Configuration Reference

## Overview

OCR Engine uses a layered configuration system. Settings are loaded from multiple sources with the following precedence (highest first):

1. **CLI flags** — command-line options passed directly
2. **Environment variables** — prefixed with `OCR_`, using `__` for nesting
3. **YAML config file** — auto-detected or specified via `--config`
4. **Built-in defaults** — hardcoded fallback values

## Configuration File

The YAML configuration file is searched in the following locations (first found wins):

1. `./config.yaml` — project root
2. `./config.yml` — project root (alternative extension)
3. `~/.config/ocr-engine/config.yaml` — user config directory

Copy `config.yaml.example` to one of these locations and customize.

## Settings Reference

### Ollama Section

| Setting | Type | Default | Env Variable | Description |
|---------|------|---------|-------------|-------------|
| `ollama.host` | string | `http://localhost:11434` | `OCR_OLLAMA__HOST` | Ollama server URL. Must start with http:// or https:// |
| `ollama.model` | string | `deepseek-ocr` | `OCR_OLLAMA__MODEL` | Vision model to use for OCR |
| `ollama.timeout` | int | `120` | `OCR_OLLAMA__TIMEOUT` | Per-request timeout in seconds (10-600) |
| `ollama.warmup` | bool | `true` | `OCR_OLLAMA__WARMUP` | Send minimal request on startup to pre-load model |

### Processing Section

| Setting | Type | Default | Env Variable | Description |
|---------|------|---------|-------------|-------------|
| `processing.dpi` | int | `300` | `OCR_PROCESSING__DPI` | PDF rendering resolution (72-1200) |
| `processing.max_workers` | int | `2` | `OCR_PROCESSING__MAX_WORKERS` | Concurrent worker threads (1-16) |
| `processing.skip_existing` | bool | `false` | `OCR_PROCESSING__SKIP_EXISTING` | Skip files with existing output |
| `processing.recursive` | bool | `false` | `OCR_PROCESSING__RECURSIVE` | Scan directories recursively |

### Output Section

| Setting | Type | Default | Env Variable | Description |
|---------|------|---------|-------------|-------------|
| `output.format` | enum | `markdown` | `OCR_OUTPUT__FORMAT` | Output format: `text` or `markdown` |
| `output.mode` | enum | `markdown` | `OCR_OUTPUT__MODE` | OCR mode: `extract`, `markdown`, or `table` |
| `output.directory` | path | `null` | `OCR_OUTPUT__DIRECTORY` | Output directory (null = same as input) |

### Retry Section

| Setting | Type | Default | Env Variable | Description |
|---------|------|---------|-------------|-------------|
| `retry.max_attempts` | int | `3` | `OCR_RETRY__MAX_ATTEMPTS` | Maximum retry attempts (1-10) |
| `retry.base_delay` | float | `5.0` | `OCR_RETRY__BASE_DELAY` | Initial retry delay in seconds (0.1-30.0) |
| `retry.backoff_multiplier` | float | `2.0` | `OCR_RETRY__BACKOFF_MULTIPLIER` | Exponential backoff multiplier (1.0-5.0) |
| `retry.max_delay` | float | `60.0` | `OCR_RETRY__MAX_DELAY` | Maximum retry delay in seconds (1.0-300.0) |

### Logging Section

| Setting | Type | Default | Env Variable | Description |
|---------|------|---------|-------------|-------------|
| `logging.level` | string | `INFO` | `OCR_LOGGING__LEVEL` | Log level: DEBUG, INFO, WARNING, ERROR, CRITICAL |
| `logging.format` | enum | `structured` | `OCR_LOGGING__FORMAT` | Log format: `structured` or `simple` |
| `logging.file` | path | `null` | `OCR_LOGGING__FILE` | Log file path (null = stderr only) |

## OCR Modes

### `extract`
Raw text extraction. Uses the prompt `Free OCR.` which instructs the model to extract all visible text without formatting.

### `markdown`
Structured markdown output. Uses the prompt `<|grounding|>Convert the document to markdown.` which preserves document structure including headings, lists, and tables.

### `table`
Table-focused extraction. Uses the prompt `<|grounding|>Given the layout of the image.` which optimizes for tabular data recognition.

## Environment Variable Examples

```bash
# Change Ollama host
export OCR_OLLAMA__HOST="http://192.168.1.100:11434"

# Use a different model
export OCR_OLLAMA__MODEL="custom-ocr-model"

# Increase DPI for better quality
export OCR_PROCESSING__DPI=600

# Enable recursive scanning
export OCR_PROCESSING__RECURSIVE=true

# Set output to plain text
export OCR_OUTPUT__FORMAT=text
```

## Example Configuration File

```yaml
ollama:
  host: "http://localhost:11434"
  model: "deepseek-ocr"
  timeout: 120
  warmup: true

processing:
  dpi: 300
  max_workers: 4
  skip_existing: true
  recursive: true

output:
  format: "markdown"
  mode: "markdown"
  directory: "./output"

retry:
  max_attempts: 3
  base_delay: 5.0
  backoff_multiplier: 2.0
  max_delay: 60.0

logging:
  level: "INFO"
  format: "structured"
  file: "./logs/ocr-engine.log"
```
