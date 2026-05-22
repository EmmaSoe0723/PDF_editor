"""export_pages_as_images のユニットテスト"""

import os

import fitz
import pytest
from PIL import Image

from src.core.converter import export_pages_as_images, pdf_to_images


@pytest.fixture
def sample_pdf(tmp_path):
    """3ページの簡単な PDF を生成する。"""
    pdf_path = tmp_path / "sample.pdf"
    doc = fitz.open()
    for i in range(3):
        page = doc.new_page(width=200, height=200)
        page.insert_text((50, 100), f"Page {i + 1}", fontsize=24)
    doc.save(str(pdf_path))
    doc.close()
    return str(pdf_path)


class TestExportPagesAsImages:
    def test_png_export_basic(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0, 2], fmt="png", dpi=72
        )
        assert len(outputs) == 2
        for p in outputs:
            assert os.path.isfile(p)
            assert p.endswith(".png")

    def test_jpeg_export_basic(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[1], fmt="jpeg", dpi=72
        )
        assert len(outputs) == 1
        assert outputs[0].endswith(".jpg")
        assert os.path.isfile(outputs[0])

    def test_filename_pattern(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0, 2], fmt="png", dpi=72,
            filename_prefix="myfile", digits=4,
        )
        names = [os.path.basename(p) for p in outputs]
        assert "myfile_page_0001.png" in names
        assert "myfile_page_0003.png" in names

    def test_default_prefix_uses_input_basename(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0], fmt="png", dpi=72,
        )
        assert os.path.basename(outputs[0]) == "sample_page_001.png"

    def test_grayscale_jpeg(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0], fmt="jpeg", dpi=72,
            color_mode="gray",
        )
        with Image.open(outputs[0]) as img:
            assert img.mode == "L"

    def test_rgb_jpeg(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0], fmt="jpeg", dpi=72,
            color_mode="rgb",
        )
        with Image.open(outputs[0]) as img:
            assert img.mode == "RGB"

    def test_png_alpha(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0], fmt="png", dpi=72,
            png_alpha=True,
        )
        with Image.open(outputs[0]) as img:
            assert img.mode in ("RGBA", "LA")

    def test_overwrite_false_raises(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0], fmt="png", dpi=72,
        )
        with pytest.raises(FileExistsError):
            export_pages_as_images(
                sample_pdf, str(out_dir), pages=[0], fmt="png", dpi=72,
                overwrite=False,
            )

    def test_overwrite_true_replaces(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0], fmt="png", dpi=72,
        )
        # 再実行しても例外にならない
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0], fmt="png", dpi=72,
        )
        assert len(outputs) == 1

    def test_progress_callback_invoked(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        calls = []

        def cb(done, total):
            calls.append((done, total))
            return True

        export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0, 1, 2], fmt="png", dpi=72,
            progress_callback=cb,
        )
        assert len(calls) == 3
        assert calls[-1] == (3, 3)

    def test_progress_callback_cancel(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        calls = []

        def cb(done, total):
            calls.append(done)
            return done < 2  # 2件処理後に中断

        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0, 1, 2], fmt="png", dpi=72,
            progress_callback=cb,
        )
        assert len(outputs) == 2

    def test_empty_pages_raises(self, sample_pdf, tmp_path):
        with pytest.raises(ValueError):
            export_pages_as_images(sample_pdf, str(tmp_path), pages=[], fmt="png")

    def test_invalid_format_raises(self, sample_pdf, tmp_path):
        with pytest.raises(ValueError):
            export_pages_as_images(
                sample_pdf, str(tmp_path), pages=[0], fmt="bmp",
            )

    def test_invalid_color_mode_raises(self, sample_pdf, tmp_path):
        with pytest.raises(ValueError):
            export_pages_as_images(
                sample_pdf, str(tmp_path), pages=[0], fmt="png", color_mode="cmyk",
            )

    def test_invalid_quality_raises(self, sample_pdf, tmp_path):
        with pytest.raises(ValueError):
            export_pages_as_images(
                sample_pdf, str(tmp_path), pages=[0], fmt="jpeg", jpeg_quality=0,
            )

    def test_pages_filtered_to_valid_range(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        # 範囲外ページは無視される
        outputs = export_pages_as_images(
            sample_pdf, str(out_dir), pages=[0, 99, 2], fmt="png", dpi=72,
        )
        assert len(outputs) == 2

    def test_dpi_affects_size(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        out72 = export_pages_as_images(
            sample_pdf, str(out_dir / "72"), pages=[0], fmt="png", dpi=72,
        )
        out150 = export_pages_as_images(
            sample_pdf, str(out_dir / "150"), pages=[0], fmt="png", dpi=150,
        )
        with Image.open(out72[0]) as img72, Image.open(out150[0]) as img150:
            assert img150.width > img72.width
            assert img150.height > img72.height


class TestBackwardCompat:
    def test_pdf_to_images_full(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        count = pdf_to_images(sample_pdf, str(out_dir), fmt="png", dpi=72)
        assert count == 3

    def test_pdf_to_images_subset(self, sample_pdf, tmp_path):
        out_dir = tmp_path / "out"
        count = pdf_to_images(
            sample_pdf, str(out_dir), fmt="jpeg", dpi=72, pages=[0, 1]
        )
        assert count == 2
