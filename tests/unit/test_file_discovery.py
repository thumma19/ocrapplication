"""Unit tests for file discovery utilities."""

from __future__ import annotations

from pathlib import Path

import pytest

from ocr_engine.exceptions.errors import FileNotFoundError_, UnsupportedFileTypeError
from ocr_engine.utils.file_discovery import (
    compute_output_path,
    discover_files,
    is_supported_file,
)


class TestIsSupportedFile:
    """Tests for the is_supported_file function."""

    @pytest.mark.parametrize("ext", [".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp", ".pdf"])
    def test_supported_extensions(self, ext: str) -> None:
        assert is_supported_file(Path(f"test{ext}"))

    @pytest.mark.parametrize("ext", [".doc", ".docx", ".xlsx", ".txt", ".html"])
    def test_unsupported_extensions(self, ext: str) -> None:
        assert not is_supported_file(Path(f"test{ext}"))

    def test_case_insensitive(self) -> None:
        assert is_supported_file(Path("test.PNG"))
        assert is_supported_file(Path("test.Pdf"))


class TestDiscoverFiles:
    """Tests for the discover_files function."""

    def test_single_supported_file(self, sample_image_path: Path) -> None:
        files = discover_files(sample_image_path)
        assert len(files) == 1
        assert files[0] == sample_image_path

    def test_single_unsupported_file_raises(self, tmp_path: Path) -> None:
        unsupported = tmp_path / "test.docx"
        unsupported.touch()
        with pytest.raises(UnsupportedFileTypeError):
            discover_files(unsupported)

    def test_nonexistent_path_raises(self) -> None:
        with pytest.raises(FileNotFoundError_):
            discover_files(Path("/nonexistent/path"))

    def test_directory_scan(self, tmp_path: Path) -> None:
        (tmp_path / "image1.png").touch()
        (tmp_path / "image2.jpg").touch()
        (tmp_path / "readme.txt").touch()
        files = discover_files(tmp_path)
        assert len(files) == 2
        assert all(f.suffix in (".png", ".jpg") for f in files)

    def test_directory_scan_sorted(self, tmp_path: Path) -> None:
        (tmp_path / "b.png").touch()
        (tmp_path / "a.png").touch()
        (tmp_path / "c.png").touch()
        files = discover_files(tmp_path)
        names = [f.name for f in files]
        assert names == sorted(names)

    def test_recursive_scan(self, tmp_path: Path) -> None:
        subdir = tmp_path / "subdir"
        subdir.mkdir()
        (tmp_path / "root.png").touch()
        (subdir / "nested.png").touch()

        non_recursive = discover_files(tmp_path, recursive=False)
        assert len(non_recursive) == 1

        recursive = discover_files(tmp_path, recursive=True)
        assert len(recursive) == 2

    def test_empty_directory(self, tmp_path: Path) -> None:
        files = discover_files(tmp_path)
        assert files == []


class TestComputeOutputPath:
    """Tests for the compute_output_path function."""

    def test_same_directory_markdown(self) -> None:
        result = compute_output_path(Path("/docs/photo.png"), None, ".md")
        assert result == Path("/docs/photo.md")

    def test_same_directory_text(self) -> None:
        result = compute_output_path(Path("/docs/photo.png"), None, ".txt")
        assert result == Path("/docs/photo.txt")

    def test_custom_output_dir(self, tmp_path: Path) -> None:
        result = compute_output_path(Path("/docs/photo.png"), tmp_path, ".md")
        assert result == tmp_path / "photo.md"

    def test_creates_output_dir(self, tmp_path: Path) -> None:
        out_dir = tmp_path / "nested" / "output"
        result = compute_output_path(Path("/docs/photo.png"), out_dir, ".md")
        assert result == out_dir / "photo.md"
        assert out_dir.is_dir()
