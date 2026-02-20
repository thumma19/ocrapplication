"""Unit tests for the retry utility."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from ocr_engine.config.schema import RetryConfig
from ocr_engine.exceptions.errors import RetryExhaustedError
from ocr_engine.utils.retry import retry_call, with_retry


@pytest.fixture
def fast_config() -> RetryConfig:
    return RetryConfig(
        max_attempts=3,
        base_delay=0.1,
        backoff_multiplier=1.0,
        max_delay=1.0,
    )


class TestWithRetryDecorator:
    """Tests for the @with_retry decorator."""

    def test_success_on_first_attempt(self, fast_config: RetryConfig) -> None:
        mock_fn = MagicMock(return_value="ok")

        @with_retry(fast_config)
        def fn() -> str:
            return mock_fn()

        assert fn() == "ok"
        assert mock_fn.call_count == 1

    def test_success_after_retries(self, fast_config: RetryConfig) -> None:
        call_count = 0

        @with_retry(fast_config, retryable_exceptions=(ValueError,))
        def fn() -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("transient")
            return "ok"

        assert fn() == "ok"
        assert call_count == 3

    def test_exhausted_raises(self, fast_config: RetryConfig) -> None:
        @with_retry(fast_config, retryable_exceptions=(ValueError,))
        def fn() -> str:
            raise ValueError("always fails")

        with pytest.raises(RetryExhaustedError) as exc_info:
            fn()
        assert exc_info.value.attempts == 3

    def test_non_retryable_exception_propagates(self, fast_config: RetryConfig) -> None:
        @with_retry(fast_config, retryable_exceptions=(ValueError,))
        def fn() -> str:
            raise TypeError("not retryable")

        with pytest.raises(TypeError):
            fn()


class TestRetryCall:
    """Tests for the retry_call function."""

    def test_success(self, fast_config: RetryConfig) -> None:
        fn = MagicMock(return_value="result")
        result = retry_call(fn, fast_config)
        assert result == "result"

    def test_retry_then_succeed(self, fast_config: RetryConfig) -> None:
        fn = MagicMock(side_effect=[ValueError("fail"), ValueError("fail"), "ok"])
        result = retry_call(fn, fast_config, retryable_exceptions=(ValueError,))
        assert result == "ok"
        assert fn.call_count == 3

    def test_all_attempts_fail(self, fast_config: RetryConfig) -> None:
        fn = MagicMock(side_effect=ValueError("always fails"))
        with pytest.raises(RetryExhaustedError):
            retry_call(fn, fast_config, retryable_exceptions=(ValueError,))
