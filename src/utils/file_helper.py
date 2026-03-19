import os


def is_pdf_file(file_path: str) -> bool:
    """ファイルがPDFかどうかを拡張子で判定する"""
    return os.path.isfile(file_path) and file_path.lower().endswith(".pdf")


def get_file_size_str(file_path: str) -> str:
    """ファイルサイズを人間が読みやすい文字列に変換する"""
    if not os.path.isfile(file_path):
        return ""
    size = os.path.getsize(file_path)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def ensure_unique_path(file_path: str) -> str:
    """同名ファイルが存在する場合、連番を付けてユニークなパスを返す"""
    if not os.path.exists(file_path):
        return file_path

    base, ext = os.path.splitext(file_path)
    counter = 1
    while os.path.exists(f"{base}_{counter}{ext}"):
        counter += 1
    return f"{base}_{counter}{ext}"
