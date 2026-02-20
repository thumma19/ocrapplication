"""Unit tests for the custom exception hierarchy."""

from __future__ import annotations

from pathlib import Path

from ocr_engine.exceptions.errors import (
    ConfigFileNotFoundError,
    ConfigValidationError,
    FileNotFoundError_,
    ImageValidationError,
    OCREngineError,
    OllamaConnectionError,
    OllamaModelError,
    OllamaTimeoutError,
    OutputWriteError,
    PDFConversionError,
    RetryExhaustedError,
    UnsupportedFileTypeError,
)


class TestExceptionHierarchy:
    """Tests that exceptions follow the correct inheritance chain."""

    def test_all_inherit_from_base(self) -> None:
        exceptions = [
            ConfigFileNotFoundError(Path("/tmp/missing")),
            ConfigValidationError("bad config"),
            OllamaConnectionError("http://localhost:11434"),
            OllamaModelError("test-model"),
            OllamaTimeoutError(30.0),
            FileNotFoundError_(Path("/tmp/missing")),
            UnsupportedFileTypeError(Path("/tmp/file.xyz")),
            PDFConversionError(Path("/tmp/bad.pdf"), "conversion failed"),
            ImageValidationError(Path("/tmp/bad.png"), "validation failed"),
            OutputWriteError(Path("/tmp/out.txt")),
            RetryExhaustedError(3),
        ]
        for exc in exceptions:
            assert isinstance(exc, OCREngineError)

    def test_ollama_connection_error_includes_host(self) -> None:
        exc = OllamaConnectionError("http://example.com:11434")
        assert "http://example.com:11434" in str(exc)
        assert exc.host == "http://example.com:11434"

    def test_ollama_connection_error_with_cause(self) -> None:
        cause = ConnectionRefusedError("refused")
        exc = OllamaConnectionError("http://localhost:11434", cause=cause)
        assert exc.cause is cause
        assert "refused" in str(exc)

    def test_ollama_model_error_includes_pull_hint(self) -> None:
        exc = OllamaModelError("deepseek-ocr")
        assert exc.details is not None
        assert "ollama pull deepseek-ocr" in exc.details

    def test_retry_exhausted_includes_count(self) -> None:
        exc = RetryExhaustedError(5)
        assert "5" in str(exc)
        assert exc.attempts == 5

    def test_retry_exhausted_with_last_error(self) -> None:
        last = ValueError("something broke")
        exc = RetryExhaustedError(3, last_error=last)
        assert exc.last_error is last
        assert "something broke" in str(exc)

    def test_unsupported_file_type_includes_extension(self) -> None:
        exc = UnsupportedFileTypeError(Path("/tmp/file.docx"))
        assert ".docx" in str(exc)
