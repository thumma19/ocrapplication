"""Image validation and preprocessing.

Validates that image files are readable, within acceptable size limits,
and in a format supported by the OCR model. Converts images to PNG byte
arrays for uniform processing.
"""

from __future__ import annotations

import io
import logging
from pathlib import Path

from PIL import Image

from ocr_engine.config.defaults import (
    MAX_IMAGE_PIXELS,
    MIN_IMAGE_DIMENSION,
    SUPPORTED_IMAGE_EXTENSIONS,
)
from ocr_engine.converters.base import BaseConverter
from ocr_engine.exceptions.errors import ImageValidationError

logger = logging.getLogger(__name__)

# Set Pillow decompression bomb limit
Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


class ImagePreprocessor(BaseConverter):
    """Validates and normalises image files for OCR processing.

    Performs the following checks:
    - File exists and is readable
    - Image can be decoded by Pillow
    - Dimensions meet minimum requirements
    - Image is within safe pixel limits

    Converts the validated image to PNG bytes for consistent downstream handling.
    """

    def supports(self, file_path: Path) -> bool:
        """Check if the file is a supported image format."""
        return file_path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS

    def convert(self, file_path: Path) -> list[bytes]:
        """Validate an image and return it as a list of one PNG byte array.

        Args:
            file_path: Path to the image file.

        Returns:
            A single-element list containing the PNG byte representation.

        Raises:
            ImageValidationError: If the image fails validation.
        """
        if not file_path.is_file():
            raise ImageValidationError(file_path, "Image file not found")

        try:
            img = Image.open(file_path)
            img.verify()
            # Re-open after verify() as it leaves the file in an unusable state
            img = Image.open(file_path)
        except Image.DecompressionBombError as exc:
            raise ImageValidationError(
                file_path,
                f"Image exceeds maximum pixel limit ({MAX_IMAGE_PIXELS:,} pixels): {exc}",
            ) from exc
        except Exception as exc:
            raise ImageValidationError(
                file_path,
                f"Cannot read image file: {exc}",
            ) from exc

        width, height = img.size
        if width < MIN_IMAGE_DIMENSION or height < MIN_IMAGE_DIMENSION:
            img.close()
            raise ImageValidationError(
                file_path,
                f"Image too small ({width}x{height}). "
                f"Minimum dimension is {MIN_IMAGE_DIMENSION}px.",
            )

        logger.debug(
            "Validated image '%s': %dx%d, mode=%s",
            file_path.name,
            width,
            height,
            img.mode,
        )

        # Convert to RGB if necessary (e.g., RGBA, P, L modes)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        # Serialize to PNG bytes
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        img.close()
        png_bytes = buffer.getvalue()

        logger.debug("Image preprocessed: %d bytes PNG", len(png_bytes))
        return [png_bytes]
