"""Exponential backoff retry decorator for transient failures.

Used primarily for Ollama API calls where the first request may fail while
the model is being loaded into memory.
"""

from __future__ import annotations

import functools
import logging
import time
from collections.abc import Callable
from typing import Any, TypeVar

from ocr_engine.config.schema import RetryConfig
from ocr_engine.exceptions.errors import RetryExhaustedError

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable[..., Any])


def with_retry(
    config: RetryConfig,
    retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[F], F]:
    """Decorator factory that retries a function with exponential backoff.

    Args:
        config: Retry configuration (max_attempts, base_delay, etc.).
        retryable_exceptions: Tuple of exception types that trigger a retry.
            Non-matching exceptions propagate immediately.

    Returns:
        A decorator that wraps the target function with retry logic.

    Raises:
        RetryExhaustedError: When all attempts have been exhausted.
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception: Exception | None = None
            for attempt in range(1, config.max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except retryable_exceptions as exc:
                    last_exception = exc
                    if attempt == config.max_attempts:
                        logger.error(
                            "All %d attempts exhausted for %s: %s",
                            config.max_attempts,
                            func.__name__,
                            exc,
                        )
                        raise RetryExhaustedError(
                            config.max_attempts, last_error=exc
                        ) from exc

                    delay = min(
                        config.base_delay * (config.backoff_multiplier ** (attempt - 1)),
                        config.max_delay,
                    )
                    logger.warning(
                        "Attempt %d/%d for %s failed (%s). Retrying in %.1fs...",
                        attempt,
                        config.max_attempts,
                        func.__name__,
                        exc,
                        delay,
                    )
                    time.sleep(delay)

            # Should not reach here, but satisfy type checker
            raise RetryExhaustedError(config.max_attempts, last_error=last_exception)

        return wrapper  # type: ignore[return-value]

    return decorator


def retry_call(
    func: Callable[..., Any],
    config: RetryConfig,
    retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
    *args: Any,
    **kwargs: Any,
) -> Any:
    """Execute a callable with retry logic without using the decorator pattern.

    This is useful when you need to retry a function call that you don't own
    or when the retry configuration is determined at runtime.

    Args:
        func: The callable to execute.
        config: Retry configuration.
        retryable_exceptions: Exception types that trigger a retry.
        *args: Positional arguments passed to func.
        **kwargs: Keyword arguments passed to func.

    Returns:
        The return value of func.

    Raises:
        RetryExhaustedError: When all attempts have been exhausted.
    """
    func_name = getattr(func, "__name__", repr(func))
    last_exception: Exception | None = None
    for attempt in range(1, config.max_attempts + 1):
        try:
            return func(*args, **kwargs)
        except retryable_exceptions as exc:
            last_exception = exc
            if attempt == config.max_attempts:
                logger.error(
                    "All %d attempts exhausted for %s: %s",
                    config.max_attempts,
                    func_name,
                    exc,
                )
                raise RetryExhaustedError(
                    config.max_attempts, last_error=exc
                ) from exc

            delay = min(
                config.base_delay * (config.backoff_multiplier ** (attempt - 1)),
                config.max_delay,
            )
            logger.warning(
                "Attempt %d/%d for %s failed (%s). Retrying in %.1fs...",
                attempt,
                config.max_attempts,
                func_name,
                exc,
                delay,
            )
            time.sleep(delay)

    raise RetryExhaustedError(config.max_attempts, last_error=last_exception)
