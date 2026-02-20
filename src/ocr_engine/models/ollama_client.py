"""Ollama API wrapper with health checking, model warm-up, and retry logic.

This module provides a high-level client for interacting with the Ollama
server's vision models. It handles connection validation, model availability
checks, and robust retry for transient failures (especially during initial
model loading).
"""

from __future__ import annotations

import base64
import logging
from pathlib import Path

import ollama
from ollama import ResponseError

from ocr_engine.config.schema import AppConfig, OCRMode
from ocr_engine.exceptions.errors import (
    OllamaConnectionError,
    OllamaModelError,
    OllamaProcessingError,
    OllamaTimeoutError,
)
from ocr_engine.models.prompts import WARMUP_PROMPT, get_prompt
from ocr_engine.utils.retry import retry_call

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for the Ollama vision model API.

    Wraps the ``ollama`` Python library to provide:
    - Connection health checks
    - Model availability verification
    - Image-based chat requests with configurable prompts
    - Automatic retry with exponential backoff
    - Model warm-up on first use

    Args:
        config: The full application configuration.
    """

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._ollama_config = config.ollama
        self._retry_config = config.retry
        self._client = ollama.Client(host=self._ollama_config.host, timeout=self._ollama_config.timeout)
        self._warmed_up = False

    def check_health(self) -> dict[str, object]:
        """Verify connectivity to the Ollama server and model availability.

        Returns:
            A dict with ``server_reachable``, ``model_available``, ``model``,
            and ``host`` keys.

        Raises:
            OllamaConnectionError: If the server is unreachable.
        """
        result: dict[str, object] = {
            "host": self._ollama_config.host,
            "model": self._ollama_config.model,
            "server_reachable": False,
            "model_available": False,
        }

        try:
            models_response = self._client.list()
            result["server_reachable"] = True
        except Exception as exc:
            raise OllamaConnectionError(self._ollama_config.host, cause=exc) from exc

        available_models = [m.model for m in models_response.models]
        # Check both exact match and prefix match (model names may include tags)
        model_name = self._ollama_config.model
        model_found = any(
            m == model_name or m.startswith(f"{model_name}:") for m in available_models
        )
        result["model_available"] = model_found
        result["available_models"] = available_models

        if not model_found:
            logger.warning(
                "Model '%s' not found. Available models: %s",
                model_name,
                available_models,
            )

        return result

    def ensure_model_available(self) -> None:
        """Verify the configured model is available, raising on failure.

        Raises:
            OllamaConnectionError: If the server is unreachable.
            OllamaModelError: If the model is not available.
        """
        health = self.check_health()
        if not health["model_available"]:
            raise OllamaModelError(self._ollama_config.model)

    def warmup(self) -> None:
        """Send a minimal request to pre-load the model into memory.

        This avoids the first real request timing out while the model is
        being loaded. The warm-up image is a tiny 1x1 pixel PNG.
        """
        if self._warmed_up:
            return

        logger.info("Warming up model '%s'...", self._ollama_config.model)

        # Minimal 1x1 white PNG (67 bytes)
        minimal_png = (
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
            b"\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00"
            b"\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00"
            b"\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82"
        )
        image_b64 = base64.b64encode(minimal_png).decode("ascii")

        try:
            self._client.chat(
                model=self._ollama_config.model,
                messages=[
                    {
                        "role": "user",
                        "content": WARMUP_PROMPT,
                        "images": [image_b64],
                    }
                ],
            )
            self._warmed_up = True
            logger.info("Model warm-up completed successfully")
        except Exception as exc:
            logger.warning("Model warm-up failed (non-fatal): %s", exc)

    def process_image(self, image_path: Path, mode: OCRMode) -> str:
        """Run OCR on a single image file.

        The request is retried according to the retry configuration to handle
        transient failures (e.g., model loading on first request).

        Args:
            image_path: Path to the image file to process.
            mode: The OCR mode determining which prompt to use.

        Returns:
            The extracted text content from the model's response.

        Raises:
            OllamaConnectionError: If the server is unreachable.
            OllamaTimeoutError: If the request exceeds the timeout.
            OllamaProcessingError: If the model returns an error.
            RetryExhaustedError: If all retry attempts fail.
        """
        prompt = get_prompt(mode)
        image_bytes = image_path.read_bytes()
        image_b64 = base64.b64encode(image_bytes).decode("ascii")

        def _do_request() -> str:
            try:
                response = self._client.chat(
                    model=self._ollama_config.model,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt,
                            "images": [image_b64],
                        }
                    ],
                )
                content = response.message.content
                if content is None:
                    raise OllamaProcessingError("Model returned empty response")
                return content
            except ResponseError as exc:
                raise OllamaProcessingError(
                    f"Ollama processing error: {exc}"
                ) from exc
            except TimeoutError as exc:
                raise OllamaTimeoutError(self._ollama_config.timeout) from exc
            except ConnectionError as exc:
                raise OllamaConnectionError(self._ollama_config.host, cause=exc) from exc

        return retry_call(
            _do_request,
            self._retry_config,
            retryable_exceptions=(OllamaProcessingError, OllamaTimeoutError, OllamaConnectionError),
        )

    def process_image_bytes(self, image_bytes: bytes, mode: OCRMode) -> str:
        """Run OCR on raw image bytes (used for PDF page images).

        Args:
            image_bytes: Raw image data (PNG format).
            mode: The OCR mode determining which prompt to use.

        Returns:
            The extracted text content from the model's response.
        """
        prompt = get_prompt(mode)
        image_b64 = base64.b64encode(image_bytes).decode("ascii")

        def _do_request() -> str:
            try:
                response = self._client.chat(
                    model=self._ollama_config.model,
                    messages=[
                        {
                            "role": "user",
                            "content": prompt,
                            "images": [image_b64],
                        }
                    ],
                )
                content = response.message.content
                if content is None:
                    raise OllamaProcessingError("Model returned empty response")
                return content
            except ResponseError as exc:
                raise OllamaProcessingError(
                    f"Ollama processing error: {exc}"
                ) from exc
            except TimeoutError as exc:
                raise OllamaTimeoutError(self._ollama_config.timeout) from exc
            except ConnectionError as exc:
                raise OllamaConnectionError(self._ollama_config.host, cause=exc) from exc

        return retry_call(
            _do_request,
            self._retry_config,
            retryable_exceptions=(OllamaProcessingError, OllamaTimeoutError, OllamaConnectionError),
        )
