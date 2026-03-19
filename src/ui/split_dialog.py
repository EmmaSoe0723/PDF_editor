import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QLabel,
    QGroupBox,
    QRadioButton,
    QSpinBox,
    QLineEdit,
    QFormLayout,
    QButtonGroup,
)

from src.core.splitter import split_pdf, extract_pages, split_each_page


class SplitDialog(QDialog):
    """PDF分割ダイアログ"""

    def __init__(self, file_path: str = "", page_count: int = 0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PDF分割")
        self.setMinimumSize(480, 400)
        self._file_path = file_path
        self._page_count = page_count
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # 入力ファイル選択
        file_group = QGroupBox("入力ファイル")
        file_layout = QHBoxLayout()
        self._file_label = QLabel(self._file_path or "ファイルを選択してください")
        self._file_label.setWordWrap(True)
        file_layout.addWidget(self._file_label, 1)
        browse_btn = QPushButton("参照...")
        browse_btn.clicked.connect(self._browse_file)
        file_layout.addWidget(browse_btn)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        self._page_info_label = QLabel(f"ページ数: {self._page_count}" if self._page_count else "")
        layout.addWidget(self._page_info_label)

        # 分割モード
        mode_group = QGroupBox("分割モード")
        mode_layout = QVBoxLayout()

        self._btn_group = QButtonGroup(self)

        # モード1: ページ範囲で分割
        self._range_radio = QRadioButton("ページ範囲で分割")
        self._range_radio.setChecked(True)
        self._btn_group.addButton(self._range_radio, 0)
        mode_layout.addWidget(self._range_radio)

        range_form = QFormLayout()
        self._range_input = QLineEdit()
        self._range_input.setPlaceholderText("例: 1-3, 4-6, 7-10")
        range_form.addRow("  範囲指定:", self._range_input)
        mode_layout.addLayout(range_form)

        # モード2: ページ抽出
        self._extract_radio = QRadioButton("特定ページを抽出")
        self._btn_group.addButton(self._extract_radio, 1)
        mode_layout.addWidget(self._extract_radio)

        extract_form = QFormLayout()
        self._extract_input = QLineEdit()
        self._extract_input.setPlaceholderText("例: 1, 3, 5, 8")
        extract_form.addRow("  ページ番号:", self._extract_input)
        mode_layout.addLayout(extract_form)

        # モード3: 1ページずつ分割
        self._each_radio = QRadioButton("1ページずつ分割")
        self._btn_group.addButton(self._each_radio, 2)
        mode_layout.addWidget(self._each_radio)

        mode_group.setLayout(mode_layout)
        layout.addWidget(mode_group)

        # 実行ボタン
        exec_layout = QHBoxLayout()
        exec_layout.addStretch()

        execute_btn = QPushButton("分割実行")
        execute_btn.setDefault(True)
        execute_btn.clicked.connect(self._execute_split)
        exec_layout.addWidget(execute_btn)

        cancel_btn = QPushButton("キャンセル")
        cancel_btn.clicked.connect(self.reject)
        exec_layout.addWidget(cancel_btn)

        layout.addLayout(exec_layout)

    def _browse_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "PDFファイルを選択", "", "PDF Files (*.pdf)")
        if path:
            self._file_path = path
            self._file_label.setText(path)
            import fitz
            doc = fitz.open(path)
            self._page_count = len(doc)
            doc.close()
            self._page_info_label.setText(f"ページ数: {self._page_count}")

    def _parse_ranges(self, text: str) -> list[tuple[int, int]]:
        """'1-3, 4-6' 形式のテキストを [(0,2), (3,5)] に変換（0-indexed）"""
        ranges = []
        for part in text.split(","):
            part = part.strip()
            if "-" in part:
                start, end = part.split("-", 1)
                ranges.append((int(start.strip()) - 1, int(end.strip()) - 1))
            elif part.isdigit():
                p = int(part) - 1
                ranges.append((p, p))
        return ranges

    def _parse_pages(self, text: str) -> list[int]:
        """'1, 3, 5' 形式のテキストを [0, 2, 4] に変換（0-indexed）"""
        pages = []
        for part in text.split(","):
            part = part.strip()
            if part.isdigit():
                pages.append(int(part) - 1)
        return pages

    def _execute_split(self):
        if not self._file_path:
            QMessageBox.warning(self, "警告", "入力ファイルを選択してください。")
            return

        mode = self._btn_group.checkedId()

        try:
            if mode == 0:
                ranges = self._parse_ranges(self._range_input.text())
                if not ranges:
                    QMessageBox.warning(self, "警告", "ページ範囲を入力してください。")
                    return
                output_dir = QFileDialog.getExistingDirectory(self, "出力先フォルダ")
                if not output_dir:
                    return
                split_pdf(self._file_path, output_dir, ranges)
                QMessageBox.information(self, "完了", f"分割が完了しました。\n{output_dir}")

            elif mode == 1:
                pages = self._parse_pages(self._extract_input.text())
                if not pages:
                    QMessageBox.warning(self, "警告", "ページ番号を入力してください。")
                    return
                output_path, _ = QFileDialog.getSaveFileName(
                    self, "保存先", "", "PDF Files (*.pdf)"
                )
                if not output_path:
                    return
                extract_pages(self._file_path, output_path, pages)
                QMessageBox.information(self, "完了", f"ページを抽出しました。\n{output_path}")

            elif mode == 2:
                output_dir = QFileDialog.getExistingDirectory(self, "出力先フォルダ")
                if not output_dir:
                    return
                split_each_page(self._file_path, output_dir)
                QMessageBox.information(self, "完了", f"1ページずつ分割しました。\n{output_dir}")

            self.accept()

        except Exception as e:
            QMessageBox.critical(self, "エラー", f"分割に失敗しました:\n{e}")
