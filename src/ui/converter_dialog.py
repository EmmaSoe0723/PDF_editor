"""変換ダイアログ — PDF⇔画像・テキスト抽出"""

import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTabWidget,
    QWidget,
    QFileDialog,
    QMessageBox,
    QLabel,
    QGroupBox,
    QFormLayout,
    QComboBox,
    QSpinBox,
    QTextEdit,
    QListWidget,
    QAbstractItemView,
    QListWidgetItem,
)

from src.core.converter import pdf_to_images, images_to_pdf, extract_text


class ConverterDialog(QDialog):
    """変換ダイアログ"""

    def __init__(self, file_path: str = "", page_count: int = 0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("変換")
        self.setMinimumSize(520, 480)
        self._file_path = file_path
        self._page_count = page_count
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        # タブ1: PDF → 画像
        export_tab = QWidget()
        export_layout = QVBoxLayout(export_tab)

        export_file_group = QGroupBox("入力PDF")
        ef_layout = QHBoxLayout()
        self._export_file_label = QLabel(self._file_path or "ファイルを選択")
        self._export_file_label.setWordWrap(True)
        ef_layout.addWidget(self._export_file_label, 1)
        ef_browse = QPushButton("参照...")
        ef_browse.clicked.connect(self._browse_export_file)
        ef_layout.addWidget(ef_browse)
        export_file_group.setLayout(ef_layout)
        export_layout.addWidget(export_file_group)

        export_settings = QGroupBox("設定")
        es_layout = QFormLayout()

        self._export_format = QComboBox()
        self._export_format.addItems(["PNG", "JPEG"])
        es_layout.addRow("フォーマット:", self._export_format)

        self._export_dpi = QSpinBox()
        self._export_dpi.setRange(72, 600)
        self._export_dpi.setValue(150)
        self._export_dpi.setSuffix(" DPI")
        es_layout.addRow("解像度:", self._export_dpi)

        export_settings.setLayout(es_layout)
        export_layout.addWidget(export_settings)

        export_btn = QPushButton("画像として書き出し")
        export_btn.clicked.connect(self._execute_export)
        export_layout.addWidget(export_btn, alignment=Qt.AlignmentFlag.AlignRight)
        export_layout.addStretch()
        tabs.addTab(export_tab, "PDF → 画像")

        # タブ2: 画像 → PDF
        import_tab = QWidget()
        import_layout = QVBoxLayout(import_tab)

        self._image_list = QListWidget()
        self._image_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        import_layout.addWidget(QLabel("変換する画像を追加してください:"))
        import_layout.addWidget(self._image_list)

        img_btn_layout = QHBoxLayout()
        add_img_btn = QPushButton("画像追加")
        add_img_btn.clicked.connect(self._add_images)
        img_btn_layout.addWidget(add_img_btn)

        rm_img_btn = QPushButton("選択を削除")
        rm_img_btn.clicked.connect(self._remove_images)
        img_btn_layout.addWidget(rm_img_btn)

        img_btn_layout.addStretch()
        import_layout.addLayout(img_btn_layout)

        import_btn = QPushButton("PDFに変換")
        import_btn.clicked.connect(self._execute_import)
        import_layout.addWidget(import_btn, alignment=Qt.AlignmentFlag.AlignRight)
        tabs.addTab(import_tab, "画像 → PDF")

        # タブ3: テキスト抽出
        text_tab = QWidget()
        text_layout = QVBoxLayout(text_tab)

        text_file_group = QGroupBox("入力PDF")
        tf_layout = QHBoxLayout()
        self._text_file_label = QLabel(self._file_path or "ファイルを選択")
        self._text_file_label.setWordWrap(True)
        tf_layout.addWidget(self._text_file_label, 1)
        tf_browse = QPushButton("参照...")
        tf_browse.clicked.connect(self._browse_text_file)
        tf_layout.addWidget(tf_browse)
        text_file_group.setLayout(tf_layout)
        text_layout.addWidget(text_file_group)

        text_btn_layout = QHBoxLayout()
        extract_btn = QPushButton("テキスト抽出")
        extract_btn.clicked.connect(self._execute_extract)
        text_btn_layout.addWidget(extract_btn)

        save_text_btn = QPushButton("テキストファイルに保存")
        save_text_btn.clicked.connect(self._save_extracted_text)
        text_btn_layout.addWidget(save_text_btn)
        text_btn_layout.addStretch()
        text_layout.addLayout(text_btn_layout)

        self._text_output = QTextEdit()
        self._text_output.setReadOnly(True)
        text_layout.addWidget(self._text_output)
        tabs.addTab(text_tab, "テキスト抽出")

        layout.addWidget(tabs)

        # 閉じるボタン
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        cancel_btn = QPushButton("閉じる")
        cancel_btn.clicked.connect(self.reject)
        close_layout.addWidget(cancel_btn)
        layout.addLayout(close_layout)

    # ── PDF → 画像 ──
    def _browse_export_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "PDFファイルを選択", "", "PDF Files (*.pdf)")
        if path:
            self._file_path = path
            self._export_file_label.setText(path)

    def _execute_export(self):
        file_path = self._file_path or self._export_file_label.text()
        if not file_path or not os.path.isfile(file_path):
            QMessageBox.warning(self, "警告", "PDFファイルを選択してください。")
            return
        output_dir = QFileDialog.getExistingDirectory(self, "出力先フォルダ")
        if not output_dir:
            return
        fmt = self._export_format.currentText().lower()
        dpi = self._export_dpi.value()
        try:
            count = pdf_to_images(file_path, output_dir, fmt=fmt, dpi=dpi)
            QMessageBox.information(self, "完了", f"{count}ページを画像に変換しました。\n{output_dir}")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"変換に失敗しました:\n{e}")

    # ── 画像 → PDF ──
    def _add_images(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "画像を選択", "", "Images (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        for f in files:
            item = QListWidgetItem(os.path.basename(f))
            item.setData(Qt.ItemDataRole.UserRole, f)
            item.setToolTip(f)
            self._image_list.addItem(item)

    def _remove_images(self):
        for item in self._image_list.selectedItems():
            self._image_list.takeItem(self._image_list.row(item))

    def _execute_import(self):
        count = self._image_list.count()
        if count == 0:
            QMessageBox.warning(self, "警告", "画像を追加してください。")
            return
        paths = [self._image_list.item(i).data(Qt.ItemDataRole.UserRole) for i in range(count)]
        output_path, _ = QFileDialog.getSaveFileName(self, "保存先", "", "PDF Files (*.pdf)")
        if not output_path:
            return
        try:
            images_to_pdf(paths, output_path)
            QMessageBox.information(self, "完了", f"画像をPDFに変換しました。\n{output_path}")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"変換に失敗しました:\n{e}")

    # ── テキスト抽出 ──
    def _browse_text_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "PDFファイルを選択", "", "PDF Files (*.pdf)")
        if path:
            self._text_file_label.setText(path)

    def _execute_extract(self):
        file_path = self._text_file_label.text()
        if not file_path or not os.path.isfile(file_path):
            QMessageBox.warning(self, "警告", "PDFファイルを選択してください。")
            return
        try:
            text = extract_text(file_path)
            self._text_output.setPlainText(text)
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"テキスト抽出に失敗しました:\n{e}")

    def _save_extracted_text(self):
        text = self._text_output.toPlainText()
        if not text:
            QMessageBox.warning(self, "警告", "先にテキストを抽出してください。")
            return
        path, _ = QFileDialog.getSaveFileName(self, "テキストファイルに保存", "", "Text Files (*.txt)")
        if path:
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                QMessageBox.information(self, "完了", f"テキストを保存しました。\n{path}")
            except Exception as e:
                QMessageBox.critical(self, "エラー", f"保存に失敗しました:\n{e}")
