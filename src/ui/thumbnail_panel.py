from PySide6.QtCore import Qt, Signal, QSize, QThread, QMutex, QMutexLocker
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtWidgets import (
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QVBoxLayout,
    QWidget,
    QLabel,
)

from src.models.document import PDFDocument


class ThumbnailWorker(QThread):
    """サムネイルを非同期でレンダリングするワーカースレッド"""

    thumbnail_ready = Signal(int, QPixmap)

    def __init__(self, document: PDFDocument, max_width: int = 150, parent=None):
        super().__init__(parent)
        self._document = document
        self._max_width = max_width
        self._cancel = False
        self._mutex = QMutex()

    def cancel(self):
        with QMutexLocker(self._mutex):
            self._cancel = True

    def run(self):
        for i in range(self._document.page_count):
            with QMutexLocker(self._mutex):
                if self._cancel:
                    return
            pixmap = self._document.render_thumbnail(i, self._max_width)
            with QMutexLocker(self._mutex):
                if self._cancel:
                    return
            self.thumbnail_ready.emit(i, pixmap)


class ThumbnailPanel(QWidget):
    """左サイドバーのサムネイル一覧パネル"""

    page_selected = Signal(int)

    THUMBNAIL_WIDTH = 150

    def __init__(self, document: PDFDocument, parent=None):
        super().__init__(parent)
        self._document = document
        self._worker: ThumbnailWorker | None = None

        self.setMinimumWidth(180)
        self.setMaximumWidth(250)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self._title_label = QLabel("ページ一覧")
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._title_label.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(self._title_label)

        self._list_widget = QListWidget()
        self._list_widget.setIconSize(QSize(self.THUMBNAIL_WIDTH, self.THUMBNAIL_WIDTH * 2))
        self._list_widget.setViewMode(QListWidget.ViewMode.ListMode)
        self._list_widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._list_widget.setSpacing(4)
        self._list_widget.setWordWrap(True)
        self._list_widget.currentRowChanged.connect(self._on_row_changed)
        layout.addWidget(self._list_widget)

        self._document.document_changed.connect(self._on_document_changed)
        self._document.page_changed.connect(self._on_page_changed)

    def _on_document_changed(self):
        self._rebuild_thumbnails()

    def _on_page_changed(self, page_num: int):
        self._list_widget.blockSignals(True)
        self._list_widget.setCurrentRow(page_num)
        self._list_widget.blockSignals(False)

    def _on_row_changed(self, row: int):
        if row >= 0:
            self.page_selected.emit(row)

    def _rebuild_thumbnails(self):
        """サムネイル一覧を再構築する"""
        if self._worker is not None:
            self._worker.cancel()
            self._worker.wait()
            self._worker = None

        self._list_widget.clear()

        if not self._document.is_open:
            return

        for i in range(self._document.page_count):
            item = QListWidgetItem(f"  ページ {i + 1}")
            item.setSizeHint(QSize(self.THUMBNAIL_WIDTH + 20, self.THUMBNAIL_WIDTH + 30))
            self._list_widget.addItem(item)

        self._worker = ThumbnailWorker(self._document, self.THUMBNAIL_WIDTH, self)
        self._worker.thumbnail_ready.connect(self._on_thumbnail_ready)
        self._worker.start()

    def _on_thumbnail_ready(self, page_num: int, pixmap: QPixmap):
        if page_num < self._list_widget.count():
            item = self._list_widget.item(page_num)
            item.setIcon(QIcon(pixmap))
            height = int(pixmap.height()) + 30
            item.setSizeHint(QSize(self.THUMBNAIL_WIDTH + 20, height))
