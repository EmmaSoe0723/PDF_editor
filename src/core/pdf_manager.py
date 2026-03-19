from src.models.document import PDFDocument


class PDFManager:
    """PDF操作の管理クラス — ドキュメントモデルを仲介する"""

    def __init__(self):
        self._document = PDFDocument()

    @property
    def document(self) -> PDFDocument:
        return self._document

    def open_file(self, file_path: str, password: str = ""):
        self._document.open(file_path, password)

    def save_file(self, file_path: str = ""):
        self._document.save(file_path)

    def close_file(self):
        self._document.close()

    def is_file_open(self) -> bool:
        return self._document.is_open
