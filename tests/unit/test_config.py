"""Unit tests for configuration schema, loader, and defaults."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import yaml

from ocr_engine.config.defaults import DEFAULT_DPI, DEFAULT_OLLAMA_HOST
from ocr_engine.config.loader import (
    _coerce_env_value,
    _collect_env_overrides,
    _deep_merge,
    load_config,
)
from ocr_engine.config.schema import (
    AppConfig,
    OCRMode,
    OllamaConfig,
    OutputConfig,
    OutputFormat,
    ProcessingConfig,
)
from ocr_engine.exceptions.errors import ConfigFileNotFoundError, ConfigValidationError


class TestDeepMerge:
    """Tests for the _deep_merge utility."""

    def test_simple_merge(self) -> None:
        base = {"a": 1, "b": 2}
        override = {"b": 3, "c": 4}
        result = _deep_merge(base, override)
        assert result == {"a": 1, "b": 3, "c": 4}

    def test_nested_merge(self) -> None:
        base = {"a": {"x": 1, "y": 2}}
        override = {"a": {"y": 3, "z": 4}}
        result = _deep_merge(base, override)
        assert result == {"a": {"x": 1, "y": 3, "z": 4}}

    def test_does_not_mutate_base(self) -> None:
        base = {"a": 1}
        override = {"a": 2}
        _deep_merge(base, override)
        assert base == {"a": 1}


class TestCoerceEnvValue:
    """Tests for environment variable type coercion."""

    def test_true_values(self) -> None:
        for val in ("true", "True", "TRUE", "yes", "1"):
            assert _coerce_env_value(val) is True

    def test_false_values(self) -> None:
        for val in ("false", "False", "FALSE", "no", "0"):
            assert _coerce_env_value(val) is False

    def test_null_values(self) -> None:
        for val in ("null", "none", "None", ""):
            assert _coerce_env_value(val) is None

    def test_integer(self) -> None:
        assert _coerce_env_value("42") == 42

    def test_float(self) -> None:
        assert _coerce_env_value("3.14") == 3.14

    def test_string(self) -> None:
        assert _coerce_env_value("hello") == "hello"


class TestCollectEnvOverrides:
    """Tests for environment variable collection."""

    def test_collects_ocr_prefixed_vars(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("OCR_OLLAMA__HOST", "http://custom:11434")
        monkeypatch.setenv("OCR_PROCESSING__DPI", "600")
        overrides = _collect_env_overrides()
        assert overrides["ollama"]["host"] == "http://custom:11434"
        assert overrides["processing"]["dpi"] == 600

    def test_ignores_non_ocr_vars(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("OTHER_VAR", "value")
        overrides = _collect_env_overrides()
        assert "other_var" not in overrides


class TestAppConfigSchema:
    """Tests for the Pydantic config schema validation."""

    def test_defaults(self) -> None:
        config = AppConfig()
        assert config.ollama.host == DEFAULT_OLLAMA_HOST
        assert config.processing.dpi == DEFAULT_DPI
        assert config.output.format == OutputFormat.MARKDOWN

    def test_ollama_host_validation_rejects_invalid(self) -> None:
        with pytest.raises(Exception):
            OllamaConfig(host="not-a-url")

    def test_ollama_host_strips_trailing_slash(self) -> None:
        config = OllamaConfig(host="http://localhost:11434/")
        assert config.host == "http://localhost:11434"

    def test_dpi_range_validation(self) -> None:
        with pytest.raises(Exception):
            ProcessingConfig(dpi=10)
        with pytest.raises(Exception):
            ProcessingConfig(dpi=9999)

    def test_output_format_enum(self) -> None:
        config = OutputConfig(format=OutputFormat.TEXT)
        assert config.format == OutputFormat.TEXT

    def test_ocr_mode_enum(self) -> None:
        config = OutputConfig(mode=OCRMode.TABLE)
        assert config.mode == OCRMode.TABLE


class TestLoadConfig:
    """Tests for the config loader."""

    def test_load_defaults(self) -> None:
        config = load_config()
        assert config.ollama.model == "deepseek-ocr"

    def test_load_from_yaml(self, tmp_path: Path) -> None:
        config_data = {
            "ollama": {"host": "http://custom:11434", "model": "custom-model"},
            "processing": {"dpi": 600},
        }
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump(config_data))
        config = load_config(config_path=config_file)
        assert config.ollama.host == "http://custom:11434"
        assert config.ollama.model == "custom-model"
        assert config.processing.dpi == 600

    def test_cli_overrides_take_precedence(self, tmp_path: Path) -> None:
        config_data = {"processing": {"dpi": 200}}
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump(config_data))
        config = load_config(
            config_path=config_file,
            cli_overrides={"processing": {"dpi": 400}},
        )
        assert config.processing.dpi == 400

    def test_missing_config_file_raises(self) -> None:
        with pytest.raises(ConfigFileNotFoundError):
            load_config(config_path=Path("/nonexistent/config.yaml"))

    def test_invalid_config_raises(self, tmp_path: Path) -> None:
        config_file = tmp_path / "config.yaml"
        config_file.write_text(yaml.dump({"processing": {"dpi": -5}}))
        with pytest.raises(ConfigValidationError):
            load_config(config_path=config_file)
