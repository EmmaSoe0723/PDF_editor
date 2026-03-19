"""スタンプ機能のコアロジック"""

import io
import fitz  # PyMuPDF
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont


PRESET_STAMPS = {
    "approved": {"text": "承認済", "color": (0, 128, 0), "border": (0, 100, 0)},
    "rejected": {"text": "却下", "color": (200, 0, 0), "border": (160, 0, 0)},
    "confidential": {"text": "社外秘", "color": (200, 0, 0), "border": (160, 0, 0)},
    "draft": {"text": "DRAFT", "color": (128, 128, 128), "border": (100, 100, 100)},
    "confidential_en": {"text": "CONFIDENTIAL", "color": (200, 0, 0), "border": (160, 0, 0)},
    "important": {"text": "重要", "color": (200, 100, 0), "border": (160, 80, 0)},
}


def generate_text_stamp_image(
    text: str,
    color: tuple[int, int, int] = (200, 0, 0),
    border_color: tuple[int, int, int] = (160, 0, 0),
    font_size: int = 48,
    padding: int = 20,
) -> bytes:
    """テキストスタンプ画像をPNGバイト列として生成する"""
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except (OSError, IOError):
        font = ImageFont.load_default()

    dummy_img = Image.new("RGBA", (1, 1))
    dummy_draw = ImageDraw.Draw(dummy_img)
    bbox = dummy_draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    img_w = text_w + padding * 2
    img_h = text_h + padding * 2
    img = Image.new("RGBA", (img_w, img_h), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)

    border_width = 3
    draw.rectangle(
        [border_width, border_width, img_w - border_width, img_h - border_width],
        outline=border_color + (220,),
        width=border_width,
    )

    draw.text(
        (padding, padding - bbox[1]),
        text,
        fill=color + (220,),
        font=font,
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_date_stamp_image(
    prefix: str = "",
    color: tuple[int, int, int] = (0, 0, 180),
    font_size: int = 36,
) -> bytes:
    """日付スタンプ画像を生成する"""
    date_str = datetime.now().strftime("%Y/%m/%d")
    text = f"{prefix}{date_str}" if prefix else date_str
    return generate_text_stamp_image(text, color=color, font_size=font_size)


def apply_stamp_to_page(
    doc: fitz.Document,
    page_num: int,
    stamp_image_bytes: bytes,
    x: float,
    y: float,
    width: float,
    height: float,
    opacity: float = 0.8,
):
    """PDFページにスタンプ画像を配置する"""
    page = doc[page_num]
    rect = fitz.Rect(x, y, x + width, y + height)
    page.insert_image(rect, stream=stamp_image_bytes, overlay=True)


def apply_stamp_from_file(
    doc: fitz.Document,
    page_num: int,
    image_path: str,
    x: float,
    y: float,
    width: float,
    height: float,
):
    """画像ファイルからスタンプを配置する"""
    page = doc[page_num]
    rect = fitz.Rect(x, y, x + width, y + height)
    page.insert_image(rect, filename=image_path, overlay=True)
