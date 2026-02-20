"""Unit tests for document converters."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from PIL import Image

from ocr_engine.converters.image_preprocessor import ImagePreprocessor
from ocr_engine.converters.pdf_converter import PDFConverter
from ocr_engine.exceptions.errors import ImageValidationError, PDFConversionError


class TestImagePreprocessor:
    """Tests for the ImagePreprocessor converter."""

    def test_supports_image_extensions(self) -> None:
        preprocessor = ImagePreprocessor()
        assert preprocessor.supports(Path("test.png"))
        assert preprocessor.supports(Path("test.jpg"))
        assert preprocessor.supports(Path("test.jpeg"))
        assert preprocessor.supports(Path("test.tiff"))
        assert preprocessor.supports(Path("test.bmp"))
        assert preprocessor.supports(Path("test.webp"))

    def test_does_not_support_pdf(self) -> None:
        preprocessor = ImagePreprocessor()
        assert not preprocessor.supports(Path("test.pdf"))

    def test_convert_valid_image(self, sample_image_path: Path) -> None:
        preprocessor = ImagePreprocessor()
        result = preprocessor.convert(sample_image_path)
        assert len(result) == 1
        assert len(result[0]) > 0
        # Verify it's valid PNG
        img = Image.open(io.BytesIO(result[0]))
        assert img.format == "PNG"

    def test_convert_missing_file_raises(self) -> None:
        preprocessor = ImagePreprocessor()
        with pytest.raises(ImageValidationError):
            preprocessor.convert(Path("/nonexistent/image.png"))

    def test_convert_invalid_image_raises(self, tmp_path: Path) -> None:
        bad_image = tmp_path / "bad.png"
        bad_image.write_bytes(b"not an image")
        preprocessor = ImagePreprocessor()
        with pytest.raises(ImageValidationError):
            preprocessor.convert(bad_image)

    def test_convert_too_small_image_raises(self, tmp_path: Path) -> None:
        tiny = tmp_path / "tiny.png"
        img = Image.new("RGB", (5, 5))
        img.save(tiny)
        preprocessor = ImagePreprocessor()
        with pytest.raises(ImageValidationError, match="too small"):
            preprocessor.convert(tiny)

    def test_convert_rgba_to_rgb(self, tmp_path: Path) -> None:
        rgba_path = tmp_path / "rgba.png"
        img = Image.new("RGBA", (100, 100), (255, 0, 0, 128))
        img.save(rgba_path)
        preprocessor = ImagePreprocessor()
        result = preprocessor.convert(rgba_path)
        assert len(result) == 1
        # Output should be valid and in RGB
        out_img = Image.open(io.BytesIO(result[0]))
        assert out_img.mode == "RGB"


class TestPDFConverter:
    """Tests for the PDFConverter."""

    def test_supports_pdf(self) -> None:
        converter = PDFConverter()
        assert converter.supports(Path("test.pdf"))
        assert converter.supports(Path("test.PDF"))

    def test_does_not_support_images(self) -> None:
        converter = PDFConverter()
        assert not converter.supports(Path("test.png"))

    def test_convert_valid_pdf(self, sample_pdf_path: Path) -> None:
        converter = PDFConverter(dpi=150)
        result = converter.convert(sample_pdf_path)
        assert len(result) >= 1
        # Each page should be valid PNG bytes
        for page_bytes in result:
            img = Image.open(io.BytesIO(page_bytes))
            assert img.format == "PNG"

    def test_convert_missing_pdf_raises(self) -> None:
        converter = PDFConverter()
        with pytest.raises(PDFConversionError):
            converter.convert(Path("/nonexistent/doc.pdf"))

    def test_convert_invalid_pdf_raises(self, tmp_path: Path) -> None:
        bad_pdf = tmp_path / "bad.pdf"
        bad_pdf.write_bytes(b"not a pdf")
        converter = PDFConverter()
        with pytest.raises(PDFConversionError):
            converter.convert(bad_pdf)

    def test_custom_dpi(self, sample_pdf_path: Path) -> None:
        low_dpi = PDFConverter(dpi=72)
        high_dpi = PDFConverter(dpi=300)
        low_result = low_dpi.convert(sample_pdf_path)
        high_result = high_dpi.convert(sample_pdf_path)
        # Higher DPI should produce larger images
        low_img = Image.open(io.BytesIO(low_result[0]))
        high_img = Image.open(io.BytesIO(high_result[0]))
        assert high_img.width > low_img.width
        assert high_img.height > low_img.height
