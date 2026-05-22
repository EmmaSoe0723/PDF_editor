"""変換ダイアログ — PDF⇔画像・テキスト抽出"""

import os
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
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
    QLineEdit,
    QCheckBox,
    QSlider,
    QProgressDialog,
)

from src.core.converter import export_pages_as_images, images_to_pdf, extract_text
from src.utils.page_range_parser import parse_page_range


class ConverterDialog(QDialog):
    """変換ダイアログ"""

    def __init__(
        self,
        file_path: str = "",
        page_count: int = 0,
        current_page: int = 0,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("変換")
        self.setMinimumSize(560, 560)
        self._file_path = file_path
        self._page_count = page_count
        self._current_page = current_page  # 0-indexed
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

        # ページ指定
        page_group = QGroupBox("ページ指定")
        pg_layout = QVBoxLayout()
        pg_input_layout = QHBoxLayout()
        self._export_page_spec = QLineEdit()
        self._export_page_spec.setPlaceholderText("例: 1,3-5,8")
        if self._page_count > 0:
            self._export_page_spec.setText(f"1-{self._page_count}")
        pg_input_layout.addWidget(self._export_page_spec, 1)
        cur_btn = QPushButton("現在のページ")
        cur_btn.clicked.connect(self._set_current_page)
        pg_input_layout.addWidget(cur_btn)
        pg_layout.addLayout(pg_input_layout)
        self._export_all_check = QCheckBox("全ページを書き出し")
        self._export_all_check.toggled.connect(self._on_all_pages_toggled)
        pg_layout.addWidget(self._export_all_check)
        page_group.setLayout(pg_layout)
        export_layout.addWidget(page_group)

        # 出力設定
        export_settings = QGroupBox("設定")
        es_layout = QFormLayout()

        self._export_format = QComboBox()
        self._export_format.addItems(["PNG", "JPEG"])
        self._export_format.currentTextChanged.connect(self._on_format_changed)
        es_layout.addRow("フォーマット:", self._export_format)

        self._export_dpi = QComboBox()
        self._export_dpi.addItems(["72", "150", "300", "600"])
        self._export_dpi.setCurrentText("150")
        es_layout.addRow("解像度 (DPI):", self._export_dpi)

        self._export_color = QComboBox()
        self._export_color.addItems(["RGB", "グレースケール"])
        es_layout.addRow("カラーモード:", self._export_color)

        # JPEG品質
        quality_layout = QHBoxLayout()
        self._export_quality = QSlider(Qt.Orientation.Horizontal)
        self._export_quality.setRange(1, 100)
        self._export_quality.setValue(90)
        self._export_quality_label = QLabel("90")
        self._export_quality.valueChanged.connect(
            lambda v: self._export_quality_label.setText(str(v))
        )
        quality_layout.addWidget(self._export_quality, 1)
        quality_layout.addWidget(self._export_quality_label)
        es_layout.addRow("JPEG品質:", quality_layout)

        # PNG透過
        self._export_alpha = QCheckBox("透過背景 (PNGのみ)")
        es_layout.addRow("", self._export_alpha)

        # ファイル名
        default_prefix = (
            os.path.splitext(os.path.basename(self._file_path))[0]
            if self._file_path
            else ""
        )
        self._export_prefix = QLineEdit(default_prefix)
        self._export_prefix.setPlaceholderText("出力ファイル名のプレフィックス")
        self._export_prefix.textChanged.connect(self._update_filename_preview)
        es_layout.addRow("ファイル名プレフィックス:", self._export_prefix)

        self._export_digits = QSpinBox()
        self._export_digits.setRange(1, 6)
        self._export_digits.setValue(3)
        self._export_digits.valueChanged.connect(self._update_filename_preview)
        es_layout.addRow("連番桁数:", self._export_digits)

        self._filename_preview_label = QLabel("")
        self._filename_preview_label.setStyleSheet("color: gray;")
        es_layout.addRow("ファイル名サンプル:", self._filename_preview_label)

        export_settings.setLayout(es_layout)
        export_layout.addWidget(export_settings)

        export_btn = QPushButton("画像として書き出し")
        export_btn.clicked.connect(self._execute_export)
        export_layout.addWidget(export_btn, alignment=Qt.AlignmentFlag.AlignRight)
        export_layout.addStretch()
        tabs.addTab(export_tab, "PDF → 画像")

        # 初期状態反映
        self._on_format_changed(self._export_format.currentText())
        self._update_filename_preview()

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
            # ページ数を再取得してデフォルト値を更新
            try:
                import fitz
                with fitz.open(path) as doc:
                    self._page_count = len(doc)
                if not self._export_all_check.isChecked():
                    self._export_page_spec.setText(f"1-{self._page_count}")
            except Exception:
                pass
            if not self._export_prefix.text().strip():
                self._export_prefix.setText(os.path.splitext(os.path.basename(path))[0])
            self._update_filename_preview()

    def _set_current_page(self):
        if self._page_count <= 0:
            QMessageBox.information(self, "情報", "PDFが読み込まれていません。")
            return
        self._export_all_check.setChecked(False)
        self._export_page_spec.setText(str(self._current_page + 1))

    def _on_all_pages_toggled(self, checked: bool):
        self._export_page_spec.setEnabled(not checked)
        if checked and self._page_count > 0:
            self._export_page_spec.setText(f"1-{self._page_count}")

    def _on_format_changed(self, text: str):
        is_jpeg = text.upper() == "JPEG"
        self._export_quality.setEnabled(is_jpeg)
        self._export_quality_label.setEnabled(is_jpeg)
        self._export_alpha.setEnabled(not is_jpeg)
        self._update_filename_preview()

    def _update_filename_preview(self):
        prefix = self._export_prefix.text().strip() or "output"
        digits = self._export_digits.value()
        ext = "jpg" if self._export_format.currentText().upper() == "JPEG" else "png"
        sample = f"{prefix}_page_{1:0{digits}d}.{ext}"
        self._filename_preview_label.setText(sample)

    def _execute_export(self):
        file_path = self._file_path or self._export_file_label.text()
        if not file_path or not os.path.isfile(file_path):
            QMessageBox.warning(self, "警告", "PDFファイルを選択してください。")
            return

        # ページ数を確認
        try:
            import fitz
            with fitz.open(file_path) as doc:
                total = len(doc)
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"PDFを開けませんでした:\n{e}")
            return

        # ページ指定をパース
        if self._export_all_check.isChecked():
            pages = list(range(total))
        else:
            try:
                pages = parse_page_range(self._export_page_spec.text(), total)
            except ValueError as e:
                QMessageBox.warning(self, "ページ指定エラー", str(e))
                return

        if not pages:
            QMessageBox.warning(self, "警告", "書き出すページがありません。")
            return

        output_dir = QFileDialog.getExistingDirectory(self, "出力先フォルダ")
        if not output_dir:
            return

        fmt = self._export_format.currentText().lower()  # "png" or "jpeg"
        dpi = int(self._export_dpi.currentText())
        color_mode = "gray" if self._export_color.currentText() == "グレースケール" else "rgb"
        quality = self._export_quality.value()
        alpha = self._export_alpha.isChecked()
        prefix = self._export_prefix.text().strip() or None
        digits = self._export_digits.value()

        # 既存ファイル衝突チェック
        ext = "jpg" if fmt == "jpeg" else "png"
        base_name = prefix or os.path.splitext(os.path.basename(file_path))[0]
        conflicts = [
            os.path.join(output_dir, f"{base_name}_page_{p + 1:0{digits}d}.{ext}")
            for p in pages
            if os.path.exists(
                os.path.join(output_dir, f"{base_name}_page_{p + 1:0{digits}d}.{ext}")
            )
        ]
        if conflicts:
            ret = QMessageBox.question(
                self,
                "上書き確認",
                f"{len(conflicts)} 件のファイルが既に存在します。上書きしますか？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ret != QMessageBox.StandardButton.Yes:
                return

        # 進捗ダイアログ
        progress = QProgressDialog("画像をエクスポート中...", "キャンセル", 0, len(pages), self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setValue(0)

        def _cb(done: int, total_n: int) -> bool:
            progress.setMaximum(total_n)
            progress.setValue(done)
            from PySide6.QtWidgets import QApplication
            QApplication.processEvents()
            return not progress.wasCanceled()

        try:
            outputs = export_pages_as_images(
                input_path=file_path,
                output_dir=output_dir,
                pages=pages,
                fmt=fmt,
                dpi=dpi,
                color_mode=color_mode,
                jpeg_quality=quality,
                png_alpha=alpha,
                filename_prefix=prefix,
                digits=digits,
                overwrite=True,
                progress_callback=_cb,
            )
        except Exception as e:
            progress.close()
            QMessageBox.critical(self, "エラー", f"変換に失敗しました:\n{e}")
            return

        progress.close()

        if progress.wasCanceled():
            QMessageBox.information(
                self,
                "中断",
                f"中断しました。{len(outputs)} 件のファイルが出力されています。",
            )
        else:
            ret = QMessageBox.question(
                self,
                "完了",
                f"{len(outputs)} ページを画像に変換しました。\n出力フォルダを開きますか？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ret == QMessageBox.StandardButton.Yes:
                QDesktopServices.openUrl(QUrl.fromLocalFile(output_dir))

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
