"""セキュリティダイアログ — パスワード設定/解除・権限制御"""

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
    QLineEdit,
    QCheckBox,
)

from src.core.security import (
    set_password,
    remove_password,
    PERM_PRINT,
    PERM_COPY,
    PERM_MODIFY,
    PERM_ANNOTATE,
)


class SecurityDialog(QDialog):
    """セキュリティ設定ダイアログ"""

    def __init__(self, file_path: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("セキュリティ設定")
        self.setMinimumSize(480, 400)
        self._file_path = file_path
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        # タブ1: パスワード設定
        set_tab = QWidget()
        set_layout = QVBoxLayout(set_tab)

        # 入力ファイル
        file_group = QGroupBox("対象ファイル")
        file_layout = QHBoxLayout()
        self._set_file_label = QLabel(self._file_path or "ファイルを選択してください")
        self._set_file_label.setWordWrap(True)
        file_layout.addWidget(self._set_file_label, 1)
        browse_btn = QPushButton("参照...")
        browse_btn.clicked.connect(self._browse_set_file)
        file_layout.addWidget(browse_btn)
        file_group.setLayout(file_layout)
        set_layout.addWidget(file_group)

        # パスワード入力
        pw_group = QGroupBox("パスワード")
        pw_layout = QFormLayout()
        self._user_pw = QLineEdit()
        self._user_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self._user_pw.setPlaceholderText("閲覧用パスワード")
        pw_layout.addRow("ユーザーPW:", self._user_pw)

        self._owner_pw = QLineEdit()
        self._owner_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self._owner_pw.setPlaceholderText("管理用パスワード")
        pw_layout.addRow("オーナーPW:", self._owner_pw)
        pw_group.setLayout(pw_layout)
        set_layout.addWidget(pw_group)

        # 権限設定
        perm_group = QGroupBox("権限設定")
        perm_layout = QVBoxLayout()
        self._perm_print = QCheckBox("印刷を許可")
        self._perm_print.setChecked(True)
        perm_layout.addWidget(self._perm_print)

        self._perm_copy = QCheckBox("コピーを許可")
        self._perm_copy.setChecked(True)
        perm_layout.addWidget(self._perm_copy)

        self._perm_modify = QCheckBox("編集を許可")
        self._perm_modify.setChecked(True)
        perm_layout.addWidget(self._perm_modify)

        self._perm_annotate = QCheckBox("注釈を許可")
        self._perm_annotate.setChecked(True)
        perm_layout.addWidget(self._perm_annotate)
        perm_group.setLayout(perm_layout)
        set_layout.addWidget(perm_group)

        # 実行ボタン
        set_btn_layout = QHBoxLayout()
        set_btn_layout.addStretch()
        set_exec_btn = QPushButton("パスワードを設定して保存")
        set_exec_btn.clicked.connect(self._execute_set_password)
        set_btn_layout.addWidget(set_exec_btn)
        set_layout.addLayout(set_btn_layout)

        tabs.addTab(set_tab, "パスワード設定")

        # タブ2: パスワード解除
        remove_tab = QWidget()
        remove_layout = QVBoxLayout(remove_tab)

        rm_file_group = QGroupBox("対象ファイル")
        rm_file_layout = QHBoxLayout()
        self._rm_file_label = QLabel(self._file_path or "ファイルを選択してください")
        self._rm_file_label.setWordWrap(True)
        rm_file_layout.addWidget(self._rm_file_label, 1)
        rm_browse_btn = QPushButton("参照...")
        rm_browse_btn.clicked.connect(self._browse_rm_file)
        rm_file_layout.addWidget(rm_browse_btn)
        rm_file_group.setLayout(rm_file_layout)
        remove_layout.addWidget(rm_file_group)

        rm_pw_group = QGroupBox("パスワード")
        rm_pw_layout = QFormLayout()
        self._rm_password = QLineEdit()
        self._rm_password.setEchoMode(QLineEdit.EchoMode.Password)
        rm_pw_layout.addRow("パスワード:", self._rm_password)
        rm_pw_group.setLayout(rm_pw_layout)
        remove_layout.addWidget(rm_pw_group)

        rm_btn_layout = QHBoxLayout()
        rm_btn_layout.addStretch()
        rm_exec_btn = QPushButton("パスワードを解除して保存")
        rm_exec_btn.clicked.connect(self._execute_remove_password)
        rm_btn_layout.addWidget(rm_exec_btn)
        remove_layout.addLayout(rm_btn_layout)

        remove_layout.addStretch()
        tabs.addTab(remove_tab, "パスワード解除")

        layout.addWidget(tabs)

        # 閉じるボタン
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        cancel_btn = QPushButton("閉じる")
        cancel_btn.clicked.connect(self.reject)
        close_layout.addWidget(cancel_btn)
        layout.addLayout(close_layout)

    def _browse_set_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "PDFファイルを選択", "", "PDF Files (*.pdf)")
        if path:
            self._file_path = path
            self._set_file_label.setText(path)

    def _browse_rm_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "PDFファイルを選択", "", "PDF Files (*.pdf)")
        if path:
            self._rm_file_label.setText(path)

    def _get_permissions(self) -> int:
        perms = 0
        if self._perm_print.isChecked():
            perms |= PERM_PRINT
        if self._perm_copy.isChecked():
            perms |= PERM_COPY
        if self._perm_modify.isChecked():
            perms |= PERM_MODIFY
        if self._perm_annotate.isChecked():
            perms |= PERM_ANNOTATE
        return perms

    def _execute_set_password(self):
        file_path = self._file_path or self._set_file_label.text()
        if not file_path or not os.path.isfile(file_path):
            QMessageBox.warning(self, "警告", "対象ファイルを選択してください。")
            return
        user_pw = self._user_pw.text()
        owner_pw = self._owner_pw.text()
        if not user_pw and not owner_pw:
            QMessageBox.warning(self, "警告", "パスワードを入力してください。")
            return

        output_path, _ = QFileDialog.getSaveFileName(self, "保存先", "", "PDF Files (*.pdf)")
        if not output_path:
            return
        try:
            set_password(file_path, output_path, user_pw, owner_pw, self._get_permissions())
            QMessageBox.information(self, "完了", f"パスワードを設定しました。\n{output_path}")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"パスワード設定に失敗しました:\n{e}")

    def _execute_remove_password(self):
        file_path = self._rm_file_label.text()
        if not file_path or not os.path.isfile(file_path):
            QMessageBox.warning(self, "警告", "対象ファイルを選択してください。")
            return
        password = self._rm_password.text()
        if not password:
            QMessageBox.warning(self, "警告", "パスワードを入力してください。")
            return

        output_path, _ = QFileDialog.getSaveFileName(self, "保存先", "", "PDF Files (*.pdf)")
        if not output_path:
            return
        try:
            remove_password(file_path, output_path, password)
            QMessageBox.information(self, "完了", f"パスワードを解除しました。\n{output_path}")
            self.accept()
        except PermissionError:
            QMessageBox.warning(self, "エラー", "パスワードが正しくありません。")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"パスワード解除に失敗しました:\n{e}")
