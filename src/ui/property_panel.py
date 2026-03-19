from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QGroupBox,
    QFormLayout,
)

from src.models.document import PDFDocument


class PropertyPanel(QWidget):
    """右サイドバーのプロパティパネル"""

    def __init__(self, document: PDFDocument, parent=None):
        super().__init__(parent)
        self._document = document

        self.setMinimumWidth(200)
        self.setMaximumWidth(300)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        # ファイル情報グループ
        file_group = QGroupBox("ファイル情報")
        file_layout = QFormLayout()
        self._file_name_label = QLabel("-")
        self._page_count_label = QLabel("-")
        self._page_size_label = QLabel("-")
        file_layout.addRow("ファイル名:", self._file_name_label)
        file_layout.addRow("ページ数:", self._page_count_label)
        file_layout.addRow("ページサイズ:", self._page_size_label)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        # 現在のページ情報グループ
        page_group = QGroupBox("現在のページ")
        page_layout = QFormLayout()
        self._current_page_label = QLabel("-")
        self._current_size_label = QLabel("-")
        page_layout.addRow("ページ番号:", self._current_page_label)
        page_layout.addRow("サイズ:", self._current_size_label)
        page_group.setLayout(page_layout)
        layout.addWidget(page_group)

        layout.addStretch()

        self._document.document_changed.connect(self._update_file_info)
        self._document.page_changed.connect(self._update_page_info)

    def _update_file_info(self):
        if not self._document.is_open:
            self._file_name_label.setText("-")
            self._page_count_label.setText("-")
            self._page_size_label.setText("-")
            self._current_page_label.setText("-")
            self._current_size_label.setText("-")
            return

        import os
        file_name = os.path.basename(self._document.file_path)
        self._file_name_label.setText(file_name)
        self._file_name_label.setToolTip(self._document.file_path)
        self._page_count_label.setText(str(self._document.page_count))
        self._update_page_info(self._document.current_page)

    def _update_page_info(self, page_num: int = 0):
        if not self._document.is_open:
            return
        self._current_page_label.setText(f"{page_num + 1} / {self._document.page_count}")
        w, h = self._document.get_page_size(page_num)
        w_mm = w * 25.4 / 72
        h_mm = h * 25.4 / 72
        self._current_size_label.setText(f"{w_mm:.0f} x {h_mm:.0f} mm")
