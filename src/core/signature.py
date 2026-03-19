"""署名機能のコアロジック"""

import os
import json
import fitz  # PyMuPDF
from pathlib import Path


SIGNATURE_DIR = Path(os.environ.get("APPDATA", Path.home())) / "PythonPDFEditor" / "signatures"


def ensure_signature_dir():
    SIGNATURE_DIR.mkdir(parents=True, exist_ok=True)


def save_signature_template(name: str, image_bytes: bytes):
    """署名テンプレートをローカルに保存する"""
    ensure_signature_dir()
    path = SIGNATURE_DIR / f"{name}.png"
    with open(path, "wb") as f:
        f.write(image_bytes)
    return str(path)


def load_signature_templates() -> list[dict]:
    """保存済みの署名テンプレート一覧を取得する"""
    ensure_signature_dir()
    templates = []
    for f in SIGNATURE_DIR.glob("*.png"):
        templates.append({
            "name": f.stem,
            "path": str(f),
        })
    return templates


def delete_signature_template(name: str):
    """署名テンプレートを削除する"""
    path = SIGNATURE_DIR / f"{name}.png"
    if path.exists():
        path.unlink()


def apply_signature_to_page(
    doc: fitz.Document,
    page_num: int,
    image_path: str,
    x: float,
    y: float,
    width: float,
    height: float,
    opacity: float = 1.0,
):
    """PDFページに署名画像を配置する"""
    page = doc[page_num]
    rect = fitz.Rect(x, y, x + width, y + height)
    page.insert_image(rect, filename=image_path, overlay=True, alpha=int(opacity * 255) if opacity < 1.0 else -1)


def apply_signature_from_bytes(
    doc: fitz.Document,
    page_num: int,
    image_bytes: bytes,
    x: float,
    y: float,
    width: float,
    height: float,
):
    """PDFページにバイト列から署名画像を配置する"""
    page = doc[page_num]
    rect = fitz.Rect(x, y, x + width, y + height)
    page.insert_image(rect, stream=image_bytes, overlay=True)
