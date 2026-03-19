"""変換機能のコアロジック — PDF⇔画像変換・テキスト抽出"""

import os
import fitz  # PyMuPDF
from PIL import Image


def pdf_to_images(
    input_path: str,
    output_dir: str,
    fmt: str = "png",
    dpi: int = 150,
    pages: list[int] | None = None,
):
    """PDFの各ページを画像として書き出す

    Args:
        input_path: 入力PDFファイルパス
        output_dir: 出力ディレクトリ
        fmt: 出力フォーマット ("png" or "jpeg")
        dpi: 解像度
        pages: 書き出すページ番号リスト (0-indexed)。Noneで全ページ。
    """
    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(input_path)
    base_name = os.path.splitext(os.path.basename(input_path))[0]
    zoom = dpi / 72.0
    mat = fitz.Matrix(zoom, zoom)

    page_range = pages if pages is not None else range(len(doc))

    for page_num in page_range:
        if page_num < 0 or page_num >= len(doc):
            continue
        page = doc[page_num]
        pix = page.get_pixmap(matrix=mat, alpha=False)
        ext = "jpg" if fmt.lower() == "jpeg" else fmt.lower()
        out_path = os.path.join(output_dir, f"{base_name}_page{page_num + 1}.{ext}")
        if fmt.lower() == "jpeg":
            pix.save(out_path, jpg_quality=90)
        else:
            pix.save(out_path)

    doc.close()
    return len(list(page_range))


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
