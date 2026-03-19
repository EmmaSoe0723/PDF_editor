import fitz  # PyMuPDF
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage, QPixmap


class PDFDocument(QObject):
    """PDFドキュメントの状態管理クラス"""

    document_changed = Signal()
    page_changed = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._doc: fitz.Document | None = None
        self._file_path: str = ""
        self._current_page: int = 0
        self._modified: bool = False

    @property
    def file_path(self) -> str:
        return self._file_path

    @property
    def is_open(self) -> bool:
        return self._doc is not None

    @property
    def page_count(self) -> int:
        if self._doc is None:
            return 0
        return len(self._doc)

    @property
    def current_page(self) -> int:
        return self._current_page

    @current_page.setter
    def current_page(self, value: int):
        if self._doc is None:
            return
        value = max(0, min(value, self.page_count - 1))
        if value != self._current_page:
            self._current_page = value
            self.page_changed.emit(self._current_page)

    @property
    def is_modified(self) -> bool:
        return self._modified

    @is_modified.setter
    def is_modified(self, value: bool):
        self._modified = value

    def open(self, file_path: str, password: str = ""):
        """PDFファイルを開く"""
        doc = fitz.open(file_path)
        if doc.is_encrypted:
            if not doc.authenticate(password):
                doc.close()
                raise PermissionError("パスワードが正しくありません。")
        self.close()
        self._doc = doc
        self._file_path = file_path
        self._current_page = 0
        self._modified = False
        self.document_changed.emit()

    def close(self):
        """ドキュメントを閉じる"""
        if self._doc is not None:
            self._doc.close()
            self._doc = None
            self._file_path = ""
            self._current_page = 0
            self._modified = False

    def save(self, file_path: str = ""):
        """PDFファイルを保存する"""
        if self._doc is None:
            return
        save_path = file_path or self._file_path
        if not save_path:
            return
        if save_path == self._file_path:
            self._doc.save(save_path, incremental=True, encryption=fitz.PDF_ENCRYPT_KEEP)
        else:
            self._doc.save(save_path)
            self._file_path = save_path
        self._modified = False

    def render_page(self, page_num: int, zoom: float = 1.0) -> QPixmap:
        """指定ページをQPixmapにレンダリングする"""
        if self._doc is None or page_num < 0 or page_num >= self.page_count:
            return QPixmap()
        page = self._doc[page_num]
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(img)

    def render_thumbnail(self, page_num: int, max_width: int = 150) -> QPixmap:
        """サムネイル用にレンダリングする"""
        if self._doc is None or page_num < 0 or page_num >= self.page_count:
            return QPixmap()
        page = self._doc[page_num]
        rect = page.rect
        zoom = max_width / rect.width if rect.width > 0 else 1.0
        return self.render_page(page_num, zoom)

    def get_page_size(self, page_num: int) -> tuple[float, float]:
        """ページサイズ (幅, 高さ) をポイント単位で取得"""
        if self._doc is None or page_num < 0 or page_num >= self.page_count:
            return (0.0, 0.0)
        rect = self._doc[page_num].rect
        return (rect.width, rect.height)

    @property
    def fitz_doc(self) -> fitz.Document | None:
        """PyMuPDFドキュメントオブジェクトへの直接アクセス"""
        return self._doc
