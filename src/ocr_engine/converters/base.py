"""Abstract base class for document converters.

Converters transform input documents into a list of image byte arrays
suitable for OCR processing.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class BaseConverter(ABC):
    """Abstract converter that produces images from a document file.

    Subclasses implement the conversion logic for specific file types
    (e.g., PDF to images, image validation/normalization).
    """

    @abstractmethod
    def convert(self, file_path: Path) -> list[bytes]:
        """Convert a document file into a list of image byte arrays.

        Each element in the returned list represents one "page" of the
        document as a PNG image in bytes.

        Args:
            file_path: Path to the input document.

        Returns:
            List of PNG image byte arrays, one per page/image.

        Raises:
            FileProcessingError: If conversion fails.
        """

    @abstractmethod
    def supports(self, file_path: Path) -> bool:
        """Check whether this converter handles the given file type.

        Args:
            file_path: Path to the input file.

        Returns:
            True if this converter can process the file.
        """
