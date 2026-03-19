import os

from PySide6.QtCore import Qt, QMimeData
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QMessageBox,
    QLabel,
    QAbstractItemView,
    QGroupBox,
)

from src.core.merger import merge_pdfs


class MergeDialog(QDialog):
    """PDF結合ダイアログ"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("PDF結合")
        self.setMinimumSize(550, 450)
        self.setAcceptDrops(True)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # 説明ラベル
        desc = QLabel("結合するPDFファイルを追加し、順序を調整してください。\n"
                       "ドラッグ&ドロップでファイルの追加や並び替えができます。")
        layout.addWidget(desc)

        # ファイルリスト
        group = QGroupBox("結合するファイル")
        group_layout = QVBoxLayout()

        self._file_list = QListWidget()
        self._file_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self._file_list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self._file_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        group_layout.addWidget(self._file_list)

        # ファイル操作ボタン
        btn_layout = QHBoxLayout()

        add_btn = QPushButton("ファイル追加")
        add_btn.clicked.connect(self._add_files)
        btn_layout.addWidget(add_btn)

        remove_btn = QPushButton("選択を削除")
        remove_btn.clicked.connect(self._remove_selected)
        btn_layout.addWidget(remove_btn)

        clear_btn = QPushButton("すべてクリア")
        clear_btn.clicked.connect(self._file_list.clear)
        btn_layout.addWidget(clear_btn)

        move_up_btn = QPushButton("▲ 上へ")
        move_up_btn.clicked.connect(self._move_up)
        btn_layout.addWidget(move_up_btn)

        move_down_btn = QPushButton("▼ 下へ")
        move_down_btn.clicked.connect(self._move_down)
        btn_layout.addWidget(move_down_btn)

        group_layout.addLayout(btn_layout)
        group.setLayout(group_layout)
        layout.addWidget(group)

        # 実行ボタン
        exec_layout = QHBoxLayout()
        exec_layout.addStretch()

        merge_btn = QPushButton("結合して保存")
        merge_btn.setDefault(True)
        merge_btn.clicked.connect(self._execute_merge)
        exec_layout.addWidget(merge_btn)

        cancel_btn = QPushButton("キャンセル")
        cancel_btn.clicked.connect(self.reject)
        exec_layout.addWidget(cancel_btn)

        layout.addLayout(exec_layout)

    def _add_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "PDFファイルを選択", "", "PDF Files (*.pdf)"
        )
        for f in files:
            self._add_file_item(f)

    def _add_file_item(self, file_path: str):
        item = QListWidgetItem(os.path.basename(file_path))
        item.setData(Qt.ItemDataRole.UserRole, file_path)
        item.setToolTip(file_path)
        self._file_list.addItem(item)

    def _remove_selected(self):
        for item in self._file_list.selectedItems():
            self._file_list.takeItem(self._file_list.row(item))

    def _move_up(self):
        row = self._file_list.currentRow()
        if row > 0:
            item = self._file_list.takeItem(row)
            self._file_list.insertItem(row - 1, item)
            self._file_list.setCurrentRow(row - 1)

    def _move_down(self):
        row = self._file_list.currentRow()
        if row < self._file_list.count() - 1:
            item = self._file_list.takeItem(row)
            self._file_list.insertItem(row + 1, item)
            self._file_list.setCurrentRow(row + 1)

    def _execute_merge(self):
        count = self._file_list.count()
        if count < 2:
            QMessageBox.warning(self, "警告", "2つ以上のPDFファイルを追加してください。")
            return

        file_paths = []
        for i in range(count):
            item = self._file_list.item(i)
            file_paths.append(item.data(Qt.ItemDataRole.UserRole))

        output_path, _ = QFileDialog.getSaveFileName(
            self, "結合ファイルの保存先", "", "PDF Files (*.pdf)"
        )
        if not output_path:
            return

        try:
            merge_pdfs(file_paths, output_path)
            QMessageBox.information(self, "完了", f"PDFを結合しました。\n{output_path}")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"結合に失敗しました:\n{e}")

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(".pdf"):
                    event.acceptProposedAction()
                    return

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith(".pdf"):
                self._add_file_item(path)
