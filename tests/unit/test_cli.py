"""Unit tests for the CLI application."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from typer.testing import CliRunner

from ocr_engine.cli.app import app

runner = CliRunner()


class TestCLIVersion:
    """Tests for the --version flag."""

    def test_version_flag(self) -> None:
        result = runner.invoke(app, ["--version"])
        assert result.exit_code == 0
        assert "ocr-engine" in result.stdout

    def test_version_short_flag(self) -> None:
        result = runner.invoke(app, ["-V"])
        assert result.exit_code == 0


class TestCLIConfigShow:
    """Tests for the config-show command."""

    def test_config_show_default(self) -> None:
        result = runner.invoke(app, ["config-show"])
        assert result.exit_code == 0
        assert "Configuration" in result.stdout

    def test_config_show_with_file(self, tmp_path: Path) -> None:
        config_file = tmp_path / "config.yaml"
        config_file.write_text("ollama:\n  host: http://custom:11434\n")
        result = runner.invoke(app, ["config-show", "-c", str(config_file)])
        assert result.exit_code == 0
        assert "custom" in result.stdout


class TestCLIHealth:
    """Tests for the health command."""

    @patch("ocr_engine.models.ollama_client.OllamaClient")
    def test_health_success(self, mock_client_cls: MagicMock) -> None:
        mock_client = mock_client_cls.return_value
        mock_client.check_health.return_value = {
            "host": "http://localhost:11434",
            "model": "deepseek-ocr",
            "server_reachable": True,
            "model_available": True,
        }
        result = runner.invoke(app, ["health"])
        assert result.exit_code == 0

    @patch("ocr_engine.models.ollama_client.OllamaClient")
    def test_health_model_missing(self, mock_client_cls: MagicMock) -> None:
        mock_client = mock_client_cls.return_value
        mock_client.check_health.return_value = {
            "host": "http://localhost:11434",
            "model": "deepseek-ocr",
            "server_reachable": True,
            "model_available": False,
            "available_models": ["llama3"],
        }
        result = runner.invoke(app, ["health"])
        assert result.exit_code == 1


class TestCLIProcess:
    """Tests for the process command."""

    def test_process_nonexistent_path(self) -> None:
        result = runner.invoke(app, ["process", "/nonexistent/path"])
        assert result.exit_code != 0

    def test_process_invalid_format(self, tmp_path: Path) -> None:
        test_file = tmp_path / "test.png"
        test_file.touch()
        result = runner.invoke(app, ["process", str(test_file), "-f", "invalid"])
        assert result.exit_code != 0

    def test_process_invalid_mode(self, tmp_path: Path) -> None:
        test_file = tmp_path / "test.png"
        test_file.touch()
        result = runner.invoke(app, ["process", str(test_file), "-m", "invalid"])
        assert result.exit_code != 0
