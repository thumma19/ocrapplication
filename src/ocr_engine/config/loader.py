"""Configuration loader that merges YAML file, environment variables, and CLI overrides.

Precedence (highest to lowest):
  1. CLI flags (passed as overrides dict)
  2. Environment variables (OCR_ prefix, double-underscore nesting)
  3. YAML configuration file
  4. Built-in defaults (from schema)
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from ocr_engine.config.schema import AppConfig
from ocr_engine.exceptions.errors import (
    ConfigFileNotFoundError,
    ConfigValidationError,
)

logger = logging.getLogger(__name__)

_ENV_PREFIX = "OCR_"
_ENV_SEPARATOR = "__"

_DEFAULT_CONFIG_LOCATIONS = (
    Path("config.yaml"),
    Path("config.yml"),
    Path.home() / ".config" / "ocr-engine" / "config.yaml",
)


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge *override* into *base*, returning a new dict."""
    merged = dict(base)
    for key, value in override.items():
        if key in merged and isinstance(merged[key], dict) and isinstance(value, dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _load_yaml(path: Path) -> dict[str, Any]:
    """Load and parse a YAML configuration file."""
    if not path.is_file():
        raise ConfigFileNotFoundError(path)
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigValidationError(f"Configuration file must be a YAML mapping, got {type(data).__name__}")
    return data


def _collect_env_overrides() -> dict[str, Any]:
    """Collect configuration values from OCR_-prefixed environment variables.

    Variable names use double underscores to denote nesting:
      OCR_OLLAMA__HOST  ->  {"ollama": {"host": "..."}}
      OCR_PROCESSING__DPI  ->  {"processing": {"dpi": "..."}}
    """
    overrides: dict[str, Any] = {}
    for key, value in os.environ.items():
        if not key.startswith(_ENV_PREFIX):
            continue
        parts = key[len(_ENV_PREFIX) :].lower().split(_ENV_SEPARATOR)
        current = overrides
        for part in parts[:-1]:
            current = current.setdefault(part, {})
        # Attempt type coercion for common types
        current[parts[-1]] = _coerce_env_value(value)
    return overrides


def _coerce_env_value(value: str) -> str | int | float | bool | None:
    """Best-effort coercion of environment variable strings to native types."""
    if value.lower() in ("true", "yes", "1"):
        return True
    if value.lower() in ("false", "no", "0"):
        return False
    if value.lower() in ("null", "none", ""):
        return None
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value


def _find_default_config() -> Path | None:
    """Search default locations for a configuration file."""
    for location in _DEFAULT_CONFIG_LOCATIONS:
        if location.is_file():
            return location
    return None


def load_config(
    config_path: Path | None = None,
    cli_overrides: dict[str, Any] | None = None,
) -> AppConfig:
    """Build the final AppConfig by merging all configuration sources.

    Args:
        config_path: Explicit path to a YAML config file. If None, searches
            default locations.
        cli_overrides: Key-value overrides from CLI flags. Keys use dot notation
            mapped to nested dict structure.

    Returns:
        A validated AppConfig instance.

    Raises:
        ConfigFileNotFoundError: If an explicitly provided config path does not exist.
        ConfigValidationError: If the merged configuration fails validation.
    """
    merged: dict[str, Any] = {}

    # Layer 1: YAML file
    if config_path is not None:
        yaml_data = _load_yaml(config_path)
        merged = _deep_merge(merged, yaml_data)
        logger.info("Loaded configuration from %s", config_path)
    else:
        default_path = _find_default_config()
        if default_path is not None:
            yaml_data = _load_yaml(default_path)
            merged = _deep_merge(merged, yaml_data)
            logger.info("Loaded configuration from %s", default_path)

    # Layer 2: Environment variables
    env_overrides = _collect_env_overrides()
    if env_overrides:
        merged = _deep_merge(merged, env_overrides)
        logger.debug("Applied environment variable overrides")

    # Layer 3: CLI overrides
    if cli_overrides:
        merged = _deep_merge(merged, cli_overrides)
        logger.debug("Applied CLI overrides")

    # Build and validate
    try:
        return AppConfig.model_validate(merged)
    except ValidationError as exc:
        raise ConfigValidationError(
            f"Invalid configuration: {exc.error_count()} validation error(s)",
            details=str(exc),
        ) from exc
