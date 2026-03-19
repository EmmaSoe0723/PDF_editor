"""バッチ処理ダイアログ — 複数ファイルへの一括操作"""

import os
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QLabel,
    QGroupBox,
    QFormLayout,
    QComboBox,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QAbstractItemView,
    QProgressBar,
    QCheckBox,
    QSpinBox,
)

from src.core.merger import merge_pdfs
from src.core.converter import pdf_to_images, add_watermark_text
from src.core.security import set_password


class BatchWorker(QThread):
    """バッチ処理ワーカースレッド"""

    progress = Signal(int, int, str)  # current, total, message
    finished_ok = Signal(str)
    finished_error = Signal(str)

    def __init__(self, operation: str, files: list[str], params: dict, parent=None):
        super().__init__(parent)
        self._operation = operation
        self._files = files
        self._params = params

    def run(self):
        total = len(self._files)
        try:
            if self._operation == "merge":
                self._do_merge(total)
            elif self._operation == "watermark":
                self._do_watermark(total)
            elif self._operation == "to_images":
                self._do_to_images(total)
            elif self._operation == "password":
                self._do_password(total)
        except Exception as e:
            self.finished_error.emit(str(e))

    def _do_merge(self, total):
        output = self._params["output_path"]
        self.progress.emit(0, 1, "結合中...")
        merge_pdfs(self._files, output)
        self.progress.emit(1, 1, "完了")
        self.finished_ok.emit(f"結合完了: {output}")

    def _do_watermark(self, total):
        import fitz
        text = self._params["text"]
        output_dir = self._params["output_dir"]
        for i, f in enumerate(self._files):
            self.progress.emit(i, total, os.path.basename(f))
            doc = fitz.open(f)
            add_watermark_text(doc, text)
            out = os.path.join(output_dir, os.path.basename(f))
            doc.save(out)
            doc.close()
        self.progress.emit(total, total, "完了")
        self.finished_ok.emit(f"透かし適用完了: {output_dir}")

    def _do_to_images(self, total):
        output_dir = self._params["output_dir"]
        fmt = self._params.get("format", "png")
        dpi = self._params.get("dpi", 150)
        for i, f in enumerate(self._files):
            self.progress.emit(i, total, os.path.basename(f))
            pdf_to_images(f, output_dir, fmt=fmt, dpi=dpi)
        self.progress.emit(total, total, "完了")
        self.finished_ok.emit(f"画像変換完了: {output_dir}")

    def _do_password(self, total):
        output_dir = self._params["output_dir"]
        user_pw = self._params.get("user_pw", "")
        owner_pw = self._params.get("owner_pw", "")
        for i, f in enumerate(self._files):
            self.progress.emit(i, total, os.path.basename(f))
            out = os.path.join(output_dir, os.path.basename(f))
            set_password(f, out, user_pw, owner_pw)
        self.progress.emit(total, total, "完了")
        self.finished_ok.emit(f"パスワード設定完了: {output_dir}")


class BatchDialog(QDialog):
    """バッチ処理ダイアログ"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("バッチ処理")
        self.setMinimumSize(560, 520)
        self._worker: BatchWorker | None = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # ファイルリスト
        file_group = QGroupBox("対象ファイル")
        file_layout = QVBoxLayout()
        self._file_list = QListWidget()
        self._file_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        file_layout.addWidget(self._file_list)

        file_btn_layout = QHBoxLayout()
        add_btn = QPushButton("ファイル追加")
        add_btn.clicked.connect(self._add_files)
        file_btn_layout.addWidget(add_btn)
        remove_btn = QPushButton("選択を削除")
        remove_btn.clicked.connect(self._remove_files)
        file_btn_layout.addWidget(remove_btn)
        clear_btn = QPushButton("すべてクリア")
        clear_btn.clicked.connect(self._file_list.clear)
        file_btn_layout.addWidget(clear_btn)
        file_btn_layout.addStretch()
        file_layout.addLayout(file_btn_layout)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        # 操作選択
        op_group = QGroupBox("操作")
        op_layout = QFormLayout()

        self._operation = QComboBox()
        self._operation.addItems([
            "PDF結合",
            "透かし（テキスト）一括適用",
            "PDF → 画像一括変換",
            "パスワード一括設定",
        ])
        self._operation.currentIndexChanged.connect(self._on_operation_changed)
        op_layout.addRow("操作:", self._operation)

        # 透かしテキスト
        self._wm_text = QLineEdit()
        self._wm_text.setPlaceholderText("透かしテキスト")
        self._wm_text.setVisible(False)
        op_layout.addRow("テキスト:", self._wm_text)

        # 画像変換設定
        self._img_format = QComboBox()
        self._img_format.addItems(["PNG", "JPEG"])
        self._img_format.setVisible(False)
        op_layout.addRow("フォーマット:", self._img_format)

        self._img_dpi = QSpinBox()
        self._img_dpi.setRange(72, 600)
        self._img_dpi.setValue(150)
        self._img_dpi.setSuffix(" DPI")
        self._img_dpi.setVisible(False)
        op_layout.addRow("解像度:", self._img_dpi)

        # パスワード設定
        self._batch_user_pw = QLineEdit()
        self._batch_user_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self._batch_user_pw.setVisible(False)
        op_layout.addRow("ユーザーPW:", self._batch_user_pw)

        self._batch_owner_pw = QLineEdit()
        self._batch_owner_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self._batch_owner_pw.setVisible(False)
        op_layout.addRow("オーナーPW:", self._batch_owner_pw)

        op_group.setLayout(op_layout)
        layout.addWidget(op_group)

        # 進捗バー
        self._progress_bar = QProgressBar()
        self._progress_bar.setVisible(False)
        layout.addWidget(self._progress_bar)

        self._progress_label = QLabel("")
        layout.addWidget(self._progress_label)

        # 実行/閉じるボタン
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._exec_btn = QPushButton("実行")
        self._exec_btn.clicked.connect(self._execute)
        btn_layout.addWidget(self._exec_btn)
        cancel_btn = QPushButton("閉じる")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

    def _on_operation_changed(self, index):
        # 透かし
        self._wm_text.setVisible(index == 1)
        # 画像変換
        self._img_format.setVisible(index == 2)
        self._img_dpi.setVisible(index == 2)
        # パスワード
        self._batch_user_pw.setVisible(index == 3)
        self._batch_owner_pw.setVisible(index == 3)

    def _add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "PDFファイルを選択", "", "PDF Files (*.pdf)")
        for f in files:
            item = QListWidgetItem(os.path.basename(f))
            item.setData(Qt.ItemDataRole.UserRole, f)
            item.setToolTip(f)
            self._file_list.addItem(item)

    def _remove_files(self):
        for item in self._file_list.selectedItems():
            self._file_list.takeItem(self._file_list.row(item))

    def _get_file_paths(self) -> list[str]:
        return [
            self._file_list.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self._file_list.count())
        ]

    def _execute(self):
        files = self._get_file_paths()
        if not files:
            QMessageBox.warning(self, "警告", "ファイルを追加してください。")
            return

        op_index = self._operation.currentIndex()
        params = {}

        if op_index == 0:  # 結合
            if len(files) < 2:
                QMessageBox.warning(self, "警告", "結合には2つ以上のファイルが必要です。")
                return
            output, _ = QFileDialog.getSaveFileName(self, "保存先", "", "PDF Files (*.pdf)")
            if not output:
                return
            params["output_path"] = output
            operation = "merge"

        elif op_index == 1:  # 透かし
            text = self._wm_text.text().strip()
            if not text:
                QMessageBox.warning(self, "警告", "透かしテキストを入力してください。")
                return
            output_dir = QFileDialog.getExistingDirectory(self, "出力先フォルダ")
            if not output_dir:
                return
            params["text"] = text
            params["output_dir"] = output_dir
            operation = "watermark"

        elif op_index == 2:  # 画像変換
            output_dir = QFileDialog.getExistingDirectory(self, "出力先フォルダ")
            if not output_dir:
                return
            params["output_dir"] = output_dir
            params["format"] = self._img_format.currentText().lower()
            params["dpi"] = self._img_dpi.value()
            operation = "to_images"

        elif op_index == 3:  # パスワード
            user_pw = self._batch_user_pw.text()
            owner_pw = self._batch_owner_pw.text()
            if not user_pw and not owner_pw:
                QMessageBox.warning(self, "警告", "パスワードを入力してください。")
                return
            output_dir = QFileDialog.getExistingDirectory(self, "出力先フォルダ")
            if not output_dir:
                return
            params["output_dir"] = output_dir
            params["user_pw"] = user_pw
            params["owner_pw"] = owner_pw
            operation = "password"
        else:
            return

        self._exec_btn.setEnabled(False)
        self._progress_bar.setVisible(True)
        self._progress_bar.setValue(0)

        self._worker = BatchWorker(operation, files, params, self)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished_ok.connect(self._on_finished_ok)
        self._worker.finished_error.connect(self._on_finished_error)
        self._worker.start()

    def _on_progress(self, current, total, message):
        self._progress_bar.setMaximum(total)
        self._progress_bar.setValue(current)
        self._progress_label.setText(f"処理中: {message} ({current}/{total})")

    def _on_finished_ok(self, message):
        self._exec_btn.setEnabled(True)
        self._progress_label.setText(message)
        QMessageBox.information(self, "完了", message)

    def _on_finished_error(self, message):
        self._exec_btn.setEnabled(True)
        self._progress_label.setText("エラー")
        QMessageBox.critical(self, "エラー", f"バッチ処理に失敗しました:\n{message}")
