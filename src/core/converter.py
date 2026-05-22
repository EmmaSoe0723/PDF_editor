"""変換機能のコアロジック — PDF⇔画像変換・テキスト抽出"""

from __future__ import annotations

import io
import os
from typing import Callable

import fitz  # PyMuPDF
from PIL import Image


def export_pages_as_images(
    input_path: str,
    output_dir: str,
    pages: list[int],
    fmt: str = "png",
    dpi: int = 150,
    color_mode: str = "rgb",
    jpeg_quality: int = 90,
    png_alpha: bool = False,
    filename_prefix: str | None = None,
    digits: int = 3,
    overwrite: bool = True,
    progress_callback: Callable[[int, int], bool] | None = None,
) -> list[str]:
    """指定ページを JPEG/PNG 画像として書き出す。

    Args:
        input_path: 入力PDFファイルパス。
        output_dir: 出力ディレクトリ (存在しなければ作成)。
        pages: 書き出すページ番号リスト (0-indexed)。
        fmt: 出力フォーマット ``"png"`` または ``"jpeg"``。
        dpi: レンダリング解像度。
        color_mode: ``"rgb"`` または ``"gray"`` (グレースケール)。
        jpeg_quality: JPEG品質 (1-100)。JPEG時のみ有効。
        png_alpha: PNG出力時に透過背景を有効化するか。
        filename_prefix: ファイル名プレフィックス。Noneなら入力PDFのベース名。
        digits: 連番のゼロ埋め桁数。
        overwrite: Falseかつ既存ファイルがあれば ``FileExistsError`` を送出する。
        progress_callback: ``(done, total) -> bool`` で進捗通知。Falseで中断。

    Returns:
        実際に書き出された出力ファイルパスのリスト。

    Raises:
        ValueError: ``pages`` が空、またはパラメータが不正な場合。
        FileExistsError: ``overwrite=False`` で既存ファイルと衝突した場合。
    """
    if not pages:
        raise ValueError("ページが指定されていません")
    fmt_lower = fmt.lower()
    if fmt_lower not in ("png", "jpeg", "jpg"):
        raise ValueError(f"未対応のフォーマット: {fmt}")
    if fmt_lower == "jpg":
        fmt_lower = "jpeg"
    if color_mode not in ("rgb", "gray"):
        raise ValueError(f"未対応のカラーモード: {color_mode}")
    if not (1 <= jpeg_quality <= 100):
        raise ValueError("jpeg_quality は 1〜100 の範囲で指定してください")
    if digits < 1:
        raise ValueError("digits は 1 以上である必要があります")

    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(input_path)
    try:
        total_doc_pages = len(doc)
        base_name = filename_prefix or os.path.splitext(os.path.basename(input_path))[0]
        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)
        ext = "jpg" if fmt_lower == "jpeg" else "png"

        # 透過は PNG のみ有効
        use_alpha = bool(png_alpha) and fmt_lower == "png"

        if color_mode == "gray":
            colorspace = fitz.csGRAY
        else:
            colorspace = fitz.csRGB

        unique_pages = sorted({p for p in pages if 0 <= p < total_doc_pages})
        if not unique_pages:
            raise ValueError("有効なページが含まれていません")

        # 上書きチェック
        if not overwrite:
            for page_num in unique_pages:
                out_path = os.path.join(
                    output_dir,
                    f"{base_name}_page_{page_num + 1:0{digits}d}.{ext}",
                )
                if os.path.exists(out_path):
                    raise FileExistsError(out_path)

        outputs: list[str] = []
        total = len(unique_pages)

        for done, page_num in enumerate(unique_pages):
            page = doc[page_num]
            pix = page.get_pixmap(
                matrix=mat,
                alpha=use_alpha if fmt_lower == "png" else False,
                colorspace=colorspace,
            )
            out_path = os.path.join(
                output_dir,
                f"{base_name}_page_{page_num + 1:0{digits}d}.{ext}",
            )

            if fmt_lower == "jpeg":
                # JPEG はアルファ非対応 / 品質指定のため Pillow 経由で保存
                img_bytes = pix.tobytes("ppm") if color_mode == "rgb" else pix.tobytes("pgm")
                with Image.open(io.BytesIO(img_bytes)) as img:
                    if color_mode == "gray":
                        img = img.convert("L")
                    else:
                        img = img.convert("RGB")
                    img.save(out_path, format="JPEG", quality=int(jpeg_quality))
            else:
                # PNG: PyMuPDF の save を直接利用
                pix.save(out_path)

            outputs.append(out_path)

            if progress_callback is not None:
                cont = progress_callback(done + 1, total)
                if cont is False:
                    break

        return outputs
    finally:
        doc.close()


def pdf_to_images(
    input_path: str,
    output_dir: str,
    fmt: str = "png",
    dpi: int = 150,
    pages: list[int] | None = None,
):
    """PDFの各ページを画像として書き出す (後方互換ラッパー)。

    Args:
        input_path: 入力PDFファイルパス
        output_dir: 出力ディレクトリ
        fmt: 出力フォーマット ("png" or "jpeg")
        dpi: 解像度
        pages: 書き出すページ番号リスト (0-indexed)。Noneで全ページ。
    """
    if pages is None:
        with fitz.open(input_path) as doc:
            pages = list(range(len(doc)))
    if not pages:
        return 0
    outputs = export_pages_as_images(
        input_path=input_path,
        output_dir=output_dir,
        pages=pages,
        fmt=fmt,
        dpi=dpi,
    )
    return len(outputs)


def images_to_pdf(image_paths: list[str], output_path: str):
    """複数画像を1つのPDFにまとめる

    Args:
        image_paths: 画像ファイルパスのリスト
        output_path: 出力PDFファイルパス
    """
    if not image_paths:
        raise ValueError("画像が指定されていません。")

    doc = fitz.open()
    for img_path in image_paths:
        img = Image.open(img_path)
        img_w, img_h = img.size
        # A4比率に近づける: ページサイズを画像の比率に合わせる (72dpi基準)
        page_w = img_w * 72 / 96
        page_h = img_h * 72 / 96
        page = doc.new_page(width=page_w, height=page_h)
        rect = fitz.Rect(0, 0, page_w, page_h)
        page.insert_image(rect, filename=img_path)
        img.close()

    doc.save(output_path)
    doc.close()


def extract_text(
    input_path: str,
    output_path: str | None = None,
    pages: list[int] | None = None,
) -> str:
    """PDFからテキストを抽出する

    Args:
        input_path: 入力PDFファイルパス
        output_path: テキスト出力先パス (Noneの場合はテキストを返すのみ)
        pages: 抽出するページ番号リスト (0-indexed)。Noneで全ページ。

    Returns:
        抽出されたテキスト
    """
    doc = fitz.open(input_path)
    page_range = pages if pages is not None else range(len(doc))
    texts = []

    for page_num in page_range:
        if page_num < 0 or page_num >= len(doc):
            continue
        page = doc[page_num]
        text = page.get_text()
        texts.append(f"--- ページ {page_num + 1} ---\n{text}")

    doc.close()
    result = "\n".join(texts)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result)

    return result


def add_watermark_text(
    doc: fitz.Document,
    text: str,
    font_size: float = 60,
    color: tuple[float, float, float] = (0.8, 0.8, 0.8),
    rotation: float = 45,
    opacity: float = 0.3,
    pages: list[int] | None = None,
):
    """全ページ（または指定ページ）にテキスト透かしを追加する"""
    page_range = pages if pages is not None else range(len(doc))

    for page_num in page_range:
        if page_num < 0 or page_num >= len(doc):
            continue
        page = doc[page_num]
        rect = page.rect
        cx, cy = rect.width / 2, rect.height / 2

        # テキストを中央に斜めに配置
        tw = fitz.TextWriter(page.rect)
        try:
            font = fitz.Font("helv")
        except Exception:
            font = fitz.Font()
        tw.append((cx - len(text) * font_size * 0.3, cy), text, font=font, fontsize=font_size)
        tw.write_text(page, color=color, morph=(fitz.Point(cx, cy), fitz.Matrix(rotation)), opacity=opacity)


def add_watermark_image(
    doc: fitz.Document,
    image_path: str,
    opacity: float = 0.3,
    pages: list[int] | None = None,
):
    """全ページ（または指定ページ）に画像透かしを追加する"""
    page_range = pages if pages is not None else range(len(doc))

    for page_num in page_range:
        if page_num < 0 or page_num >= len(doc):
            continue
        page = doc[page_num]
        rect = page.rect
        # 画像をページ中央に配置（ページの50%サイズ）
        img = fitz.Pixmap(image_path)
        img_w, img_h = img.width, img.height
        scale = min(rect.width * 0.5 / img_w, rect.height * 0.5 / img_h)
        w = img_w * scale
        h = img_h * scale
        x = (rect.width - w) / 2
        y = (rect.height - h) / 2
        img_rect = fitz.Rect(x, y, x + w, y + h)
        page.insert_image(img_rect, filename=image_path, overlay=True)
