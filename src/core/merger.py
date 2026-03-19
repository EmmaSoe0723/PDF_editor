import fitz  # PyMuPDF


def merge_pdfs(file_paths: list[str], output_path: str):
    """複数のPDFファイルを1つに結合して保存する

    Args:
        file_paths: 結合するPDFファイルパスのリスト（順序通りに結合）
        output_path: 出力先PDFファイルパス
    """
    if not file_paths:
        raise ValueError("結合するファイルが指定されていません。")

    result = fitz.open()
    try:
        for path in file_paths:
            doc = fitz.open(path)
            result.insert_pdf(doc)
            doc.close()
        result.save(output_path)
    finally:
        result.close()


def merge_page_ranges(
    file_paths: list[str],
    page_ranges: list[tuple[int, int] | None],
    output_path: str,
):
    """ページ範囲を指定して結合する

    Args:
        file_paths: PDFファイルパスのリスト
        page_ranges: 各ファイルのページ範囲 (from_page, to_page) 0-indexed。
                     Noneの場合は全ページ。
        output_path: 出力先PDFファイルパス
    """
    if len(file_paths) != len(page_ranges):
        raise ValueError("ファイル数とページ範囲指定の数が一致しません。")

    result = fitz.open()
    try:
        for path, pr in zip(file_paths, page_ranges):
            doc = fitz.open(path)
            if pr is None:
                result.insert_pdf(doc)
            else:
                from_page, to_page = pr
                result.insert_pdf(doc, from_page=from_page, to_page=to_page)
            doc.close()
        result.save(output_path)
    finally:
        result.close()
