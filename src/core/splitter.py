import os
import fitz  # PyMuPDF


def split_pdf(input_path: str, output_dir: str, ranges: list[tuple[int, int]]):
    """PDFを指定ページ範囲で分割して保存する

    Args:
        input_path: 入力PDFファイルパス
        output_dir: 出力ディレクトリ
        ranges: ページ範囲のリスト [(from, to), ...] 0-indexed, inclusive
    """
    if not ranges:
        raise ValueError("分割範囲が指定されていません。")

    os.makedirs(output_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(input_path))[0]

    doc = fitz.open(input_path)
    try:
        for idx, (from_page, to_page) in enumerate(ranges, start=1):
            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=from_page, to_page=to_page)
            out_path = os.path.join(output_dir, f"{base_name}_part{idx}.pdf")
            new_doc.save(out_path)
            new_doc.close()
    finally:
        doc.close()


def extract_pages(input_path: str, output_path: str, pages: list[int]):
    """指定ページのみを抽出して新規PDFとして保存する

    Args:
        input_path: 入力PDFファイルパス
        output_path: 出力PDFファイルパス
        pages: 抽出するページ番号のリスト (0-indexed)
    """
    if not pages:
        raise ValueError("抽出するページが指定されていません。")

    doc = fitz.open(input_path)
    try:
        new_doc = fitz.open()
        for page_num in sorted(pages):
            if 0 <= page_num < len(doc):
                new_doc.insert_pdf(doc, from_page=page_num, to_page=page_num)
        new_doc.save(output_path)
        new_doc.close()
    finally:
        doc.close()


def split_each_page(input_path: str, output_dir: str):
    """PDFを1ページずつに分割する

    Args:
        input_path: 入力PDFファイルパス
        output_dir: 出力ディレクトリ
    """
    doc = fitz.open(input_path)
    try:
        ranges = [(i, i) for i in range(len(doc))]
        split_pdf(input_path, output_dir, ranges)
    finally:
        doc.close()
