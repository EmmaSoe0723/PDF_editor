import os

from PySide6.QtCore import Qt, QMimeData
from PySide6.QtGui import QAction, QKeySequence, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QMainWindow,
    QSplitter,
    QFileDialog,
    QMessageBox,
    QStatusBar,
    QLabel,
    QMenuBar,
    QInputDialog,
)

from src.core.pdf_manager import PDFManager
from src.models.document import PDFDocument
from src.models.commands import (
    CommandHistory,
    DeletePageCommand,
    RotatePageCommand,
    MovePageCommand,
    InsertBlankPageCommand,
)
from src.ui.preview_widget import PreviewWidget
from src.ui.thumbnail_panel import ThumbnailPanel
from src.ui.property_panel import PropertyPanel
from src.ui.toolbar import NavigationToolbar
from src.ui.merge_dialog import MergeDialog
from src.ui.split_dialog import SplitDialog
from src.ui.signature_dialog import SignatureDialog
from src.ui.stamp_dialog import StampDialog
from src.ui.annotation_toolbar import AnnotationToolbar
from src.core.annotator import apply_annotation
from src.core.signature import apply_signature_from_bytes
from src.core.stamp import apply_stamp_to_page
from src.core.converter import add_watermark_text, add_watermark_image
from src.models.annotation import AnnotationData
from src.ui.security_dialog import SecurityDialog
from src.ui.converter_dialog import ConverterDialog
from src.ui.watermark_dialog import WatermarkDialog
from src.ui.batch_dialog import BatchDialog
from src.utils.config import AppConfig
from src.utils.file_helper import is_pdf_file
from src.utils.theme import apply_theme


class MainWindow(QMainWindow):
    """アプリケーションのメインウィンドウ"""

    APP_TITLE = "PDF Editor"

    def __init__(self):
        super().__init__()
        self._config = AppConfig()
        self._pdf_manager = PDFManager()
        self._document = self._pdf_manager.document
        self._command_history = CommandHistory()

        self._init_ui()
        self._init_menu()
        self._init_toolbar()
        self._init_statusbar()
        self._connect_signals()
        self._restore_geometry()
        self._update_title()

        self.setAcceptDrops(True)

    # ─── UI初期化 ─────────────────────────────────────────

    def _init_ui(self):
        self.setWindowTitle(self.APP_TITLE)
        self.resize(1200, 800)

        self._thumbnail_panel = ThumbnailPanel(self._document, self)
        self._preview_widget = PreviewWidget(self._document, self)
        self._property_panel = PropertyPanel(self._document, self)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._thumbnail_panel)
        splitter.addWidget(self._preview_widget)
        splitter.addWidget(self._property_panel)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        splitter.setSizes([200, 700, 250])

        self.setCentralWidget(splitter)

    def _init_menu(self):
        menubar = self.menuBar()

        # ── ファイルメニュー ──
        file_menu = menubar.addMenu("ファイル(&F)")

        self._open_action = QAction("開く(&O)", self)
        self._open_action.setShortcut(QKeySequence.StandardKey.Open)
        self._open_action.triggered.connect(self._on_open)
        file_menu.addAction(self._open_action)

        self._recent_menu = file_menu.addMenu("最近使ったファイル")
        self._update_recent_menu()

        file_menu.addSeparator()

        self._save_action = QAction("上書き保存(&S)", self)
        self._save_action.setShortcut(QKeySequence.StandardKey.Save)
        self._save_action.triggered.connect(self._on_save)
        self._save_action.setEnabled(False)
        file_menu.addAction(self._save_action)

        self._save_as_action = QAction("名前を付けて保存(&A)", self)
        self._save_as_action.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self._save_as_action.triggered.connect(self._on_save_as)
        self._save_as_action.setEnabled(False)
        file_menu.addAction(self._save_as_action)

        file_menu.addSeparator()

        self._close_action = QAction("閉じる(&C)", self)
        self._close_action.setShortcut(QKeySequence("Ctrl+W"))
        self._close_action.triggered.connect(self._on_close_file)
        self._close_action.setEnabled(False)
        file_menu.addAction(self._close_action)

        file_menu.addSeparator()

        exit_action = QAction("終了(&X)", self)
        exit_action.setShortcut(QKeySequence("Alt+F4"))
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # ── 表示メニュー ──
        self._view_menu = menubar.addMenu("表示(&V)")
        view_menu = self._view_menu

        self._toggle_thumbnail_action = QAction("サムネイルパネル", self)
        self._toggle_thumbnail_action.setCheckable(True)
        self._toggle_thumbnail_action.setChecked(True)
        self._toggle_thumbnail_action.toggled.connect(
            lambda checked: self._thumbnail_panel.setVisible(checked)
        )
        view_menu.addAction(self._toggle_thumbnail_action)

        self._toggle_property_action = QAction("プロパティパネル", self)
        self._toggle_property_action.setCheckable(True)
        self._toggle_property_action.setChecked(True)
        self._toggle_property_action.toggled.connect(
            lambda checked: self._property_panel.setVisible(checked)
        )
        view_menu.addAction(self._toggle_property_action)

        # ── 編集メニュー ──
        edit_menu = menubar.addMenu("編集(&E)")

        self._undo_action = QAction("元に戻す(&Z)", self)
        self._undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        self._undo_action.triggered.connect(self._on_undo)
        self._undo_action.setEnabled(False)
        edit_menu.addAction(self._undo_action)

        self._redo_action = QAction("やり直し(&Y)", self)
        self._redo_action.setShortcut(QKeySequence.StandardKey.Redo)
        self._redo_action.triggered.connect(self._on_redo)
        self._redo_action.setEnabled(False)
        edit_menu.addAction(self._redo_action)

        edit_menu.addSeparator()

        self._delete_page_action = QAction("ページを削除", self)
        self._delete_page_action.setShortcut(QKeySequence("Delete"))
        self._delete_page_action.triggered.connect(self._on_delete_page)
        self._delete_page_action.setEnabled(False)
        edit_menu.addAction(self._delete_page_action)

        rotate_menu = edit_menu.addMenu("ページを回転")
        self._rotate_90_action = QAction("90° 右回転", self)
        self._rotate_90_action.triggered.connect(lambda: self._on_rotate_page(90))
        self._rotate_90_action.setEnabled(False)
        rotate_menu.addAction(self._rotate_90_action)

        self._rotate_180_action = QAction("180° 回転", self)
        self._rotate_180_action.triggered.connect(lambda: self._on_rotate_page(180))
        self._rotate_180_action.setEnabled(False)
        rotate_menu.addAction(self._rotate_180_action)

        self._rotate_270_action = QAction("90° 左回転", self)
        self._rotate_270_action.triggered.connect(lambda: self._on_rotate_page(270))
        self._rotate_270_action.setEnabled(False)
        rotate_menu.addAction(self._rotate_270_action)

        self._insert_blank_action = QAction("空白ページを挿入", self)
        self._insert_blank_action.triggered.connect(self._on_insert_blank_page)
        self._insert_blank_action.setEnabled(False)
        edit_menu.addAction(self._insert_blank_action)

        # ── ツールメニュー ──
        self._tools_menu = menubar.addMenu("ツール(&T)")

        merge_action = QAction("PDF結合...", self)
        merge_action.triggered.connect(self._on_merge)
        self._tools_menu.addAction(merge_action)

        self._split_action = QAction("PDF分割...", self)
        self._split_action.triggered.connect(self._on_split)
        self._tools_menu.addAction(self._split_action)

        self._tools_menu.addSeparator()

        signature_action = QAction("署名...", self)
        signature_action.triggered.connect(self._on_signature)
        self._tools_menu.addAction(signature_action)

        stamp_action = QAction("スタンプ...", self)
        stamp_action.triggered.connect(self._on_stamp)
        self._tools_menu.addAction(stamp_action)

        watermark_action = QAction("透かし（ウォーターマーク）...", self)
        watermark_action.triggered.connect(self._on_watermark)
        self._tools_menu.addAction(watermark_action)

        self._tools_menu.addSeparator()

        security_action = QAction("セキュリティ設定...", self)
        security_action.triggered.connect(self._on_security)
        self._tools_menu.addAction(security_action)

        converter_action = QAction("変換...", self)
        converter_action.triggered.connect(self._on_converter)
        self._tools_menu.addAction(converter_action)

        self._tools_menu.addSeparator()

        batch_action = QAction("バッチ処理...", self)
        batch_action.triggered.connect(self._on_batch)
        self._tools_menu.addAction(batch_action)

        # ── 表示メニューにテーマを追加 ──
        self._view_menu.addSeparator()

        theme_menu = self._view_menu.addMenu("テーマ")
        self._theme_light_action = QAction("ライト", self)
        self._theme_light_action.setCheckable(True)
        self._theme_light_action.setChecked(self._config.get("theme", "light") == "light")
        self._theme_light_action.triggered.connect(lambda: self._set_theme("light"))
        theme_menu.addAction(self._theme_light_action)

        self._theme_dark_action = QAction("ダーク", self)
        self._theme_dark_action.setCheckable(True)
        self._theme_dark_action.setChecked(self._config.get("theme", "light") == "dark")
        self._theme_dark_action.triggered.connect(lambda: self._set_theme("dark"))
        theme_menu.addAction(self._theme_dark_action)

        # ── ヘルプメニュー ──
        help_menu = menubar.addMenu("ヘルプ(&H)")
        about_action = QAction("このアプリについて(&A)", self)
        about_action.triggered.connect(self._on_about)
        help_menu.addAction(about_action)

    def _init_toolbar(self):
        self._nav_toolbar = NavigationToolbar(self)
        self.addToolBar(self._nav_toolbar)

        self._ann_toolbar = AnnotationToolbar(self)
        self.addToolBarBreak()
        self.addToolBar(self._ann_toolbar)

    def _init_statusbar(self):
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)

        self._status_file_label = QLabel("ファイル未読み込み")
        self._status_page_label = QLabel("")
        self._status_zoom_label = QLabel("")

        self._statusbar.addWidget(self._status_file_label, 1)
        self._statusbar.addPermanentWidget(self._status_page_label)
        self._statusbar.addPermanentWidget(self._status_zoom_label)

    # ─── シグナル接続 ─────────────────────────────────────

    def _connect_signals(self):
        self._document.document_changed.connect(self._on_document_state_changed)
        self._document.page_changed.connect(self._on_page_state_changed)
        self._preview_widget.zoom_changed.connect(self._on_zoom_changed)

        self._thumbnail_panel.page_selected.connect(self._on_thumbnail_selected)
        self._nav_toolbar.page_requested.connect(self._on_page_requested)
        self._nav_toolbar.zoom_in_requested.connect(self._preview_widget.zoom_in)
        self._nav_toolbar.zoom_out_requested.connect(self._preview_widget.zoom_out)
        self._nav_toolbar.zoom_fit_width_requested.connect(self._preview_widget.zoom_fit_width)
        self._nav_toolbar.zoom_fit_page_requested.connect(self._preview_widget.zoom_fit_page)
        self._nav_toolbar.spread_toggled.connect(
            lambda checked: setattr(self._preview_widget, "spread_mode", checked)
        )

        # 注釈ツールバー
        self._ann_toolbar.mode_changed.connect(self._preview_widget.set_annotation_mode)
        self._ann_toolbar.color_changed.connect(self._preview_widget.set_annotation_color)
        self._ann_toolbar.stroke_width_changed.connect(self._preview_widget.set_stroke_width)
        self._preview_widget.annotation_created.connect(self._on_annotation_created)

    # ─── ファイル操作 ─────────────────────────────────────

    def _on_open(self):
        last_dir = self._config.get("last_open_dir", "")
        file_path, _ = QFileDialog.getOpenFileName(
            self, "PDFファイルを開く", last_dir, "PDF Files (*.pdf);;All Files (*)"
        )
        if file_path:
            self._open_pdf(file_path)

    def _open_pdf(self, file_path: str):
        if not is_pdf_file(file_path):
            QMessageBox.warning(self, "エラー", "有効なPDFファイルではありません。")
            return
        try:
            self._pdf_manager.open_file(file_path)
            self._config.set("last_open_dir", os.path.dirname(file_path))
            self._config.add_recent_file(file_path)
            self._config.save()
            self._update_recent_menu()
            self._preview_widget.zoom_fit_width()
        except PermissionError:
            password, ok = QInputDialog.getText(
                self, "パスワード入力", "このPDFはパスワードで保護されています。\nパスワードを入力してください:",
                echo=QInputDialog.InputMode.TextInput,
            )
            if ok and password:
                try:
                    self._pdf_manager.open_file(file_path, password)
                    self._config.add_recent_file(file_path)
                    self._config.save()
                    self._update_recent_menu()
                    self._preview_widget.zoom_fit_width()
                except PermissionError:
                    QMessageBox.warning(self, "エラー", "パスワードが正しくありません。")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"ファイルを開けませんでした:\n{e}")

    def _on_save(self):
        if not self._document.is_open:
            return
        try:
            self._pdf_manager.save_file()
            self._update_title()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"保存に失敗しました:\n{e}")

    def _on_save_as(self):
        if not self._document.is_open:
            return
        last_dir = self._config.get("last_save_dir", os.path.dirname(self._document.file_path))
        file_path, _ = QFileDialog.getSaveFileName(
            self, "名前を付けて保存", last_dir, "PDF Files (*.pdf)"
        )
        if file_path:
            try:
                self._pdf_manager.save_file(file_path)
                self._config.set("last_save_dir", os.path.dirname(file_path))
                self._config.save()
                self._update_title()
            except Exception as e:
                QMessageBox.critical(self, "エラー", f"保存に失敗しました:\n{e}")

    def _on_close_file(self):
        if self._document.is_modified:
            ret = QMessageBox.question(
                self, "確認", "変更が保存されていません。保存しますか？",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if ret == QMessageBox.StandardButton.Save:
                self._on_save()
            elif ret == QMessageBox.StandardButton.Cancel:
                return

        self._pdf_manager.close_file()
        self._update_title()

    # ─── 最近使ったファイル ────────────────────────────────

    def _update_recent_menu(self):
        self._recent_menu.clear()
        recent = self._config.get_recent_files()
        if not recent:
            action = QAction("(なし)", self)
            action.setEnabled(False)
            self._recent_menu.addAction(action)
            return
        for path in recent:
            display = os.path.basename(path)
            action = QAction(display, self)
            action.setToolTip(path)
            action.setData(path)
            action.triggered.connect(lambda checked, p=path: self._open_pdf(p))
            self._recent_menu.addAction(action)
        self._recent_menu.addSeparator()
        clear_action = QAction("履歴をクリア", self)
        clear_action.triggered.connect(self._clear_recent)
        self._recent_menu.addAction(clear_action)

    def _clear_recent(self):
        self._config.clear_recent_files()
        self._update_recent_menu()

    # ─── ドラッグ&ドロップ ─────────────────────────────────

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(".pdf"):
                    event.acceptProposedAction()
                    return

    def dropEvent(self, event: QDropEvent):
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.lower().endswith(".pdf"):
                self._open_pdf(file_path)
                break

    # ─── 状態更新 ──────────────────────────────────────────

    def _on_document_state_changed(self):
        is_open = self._document.is_open
        self._save_action.setEnabled(is_open)
        self._save_as_action.setEnabled(is_open)
        self._close_action.setEnabled(is_open)
        self._delete_page_action.setEnabled(is_open)
        self._rotate_90_action.setEnabled(is_open)
        self._rotate_180_action.setEnabled(is_open)
        self._rotate_270_action.setEnabled(is_open)
        self._insert_blank_action.setEnabled(is_open)
        self._update_undo_redo_state()
        self._update_title()

        if is_open:
            self._status_file_label.setText(os.path.basename(self._document.file_path))
            self._on_page_state_changed(self._document.current_page)
        else:
            self._status_file_label.setText("ファイル未読み込み")
            self._status_page_label.setText("")
            self._nav_toolbar.update_page_info(0, 0)

    def _on_page_state_changed(self, page_num: int):
        count = self._document.page_count
        self._status_page_label.setText(f"ページ {page_num + 1} / {count}")
        self._nav_toolbar.update_page_info(page_num, count)

    def _on_zoom_changed(self, zoom: float):
        self._status_zoom_label.setText(f"  {zoom * 100:.0f}%  ")
        self._nav_toolbar.update_zoom(zoom)

    def _on_thumbnail_selected(self, page_num: int):
        self._document.current_page = page_num

    def _on_page_requested(self, page_num: int):
        self._document.current_page = page_num

    def _update_title(self):
        if self._document.is_open:
            name = os.path.basename(self._document.file_path)
            modified = " *" if self._document.is_modified else ""
            self.setWindowTitle(f"{name}{modified} - {self.APP_TITLE}")
        else:
            self.setWindowTitle(self.APP_TITLE)

    # ─── ウィンドウ状態保存/復元 ───────────────────────────

    def _restore_geometry(self):
        geo = self._config.get("window_geometry")
        if geo:
            try:
                from PySide6.QtCore import QByteArray
                self.restoreGeometry(QByteArray.fromHex(geo.encode()))
            except Exception:
                pass

    def closeEvent(self, event):
        if self._document.is_modified:
            ret = QMessageBox.question(
                self, "確認", "変更が保存されていません。保存しますか？",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
            )
            if ret == QMessageBox.StandardButton.Save:
                self._on_save()
            elif ret == QMessageBox.StandardButton.Cancel:
                event.ignore()
                return

        self._config.set("window_geometry", self.saveGeometry().toHex().data().decode())
        self._config.save()
        self._pdf_manager.close_file()
        super().closeEvent(event)

    # ─── Undo / Redo ───────────────────────────────────────

    def _on_undo(self):
        if self._command_history.undo():
            self._document.document_changed.emit()
            self._update_undo_redo_state()

    def _on_redo(self):
        if self._command_history.redo():
            self._document.document_changed.emit()
            self._update_undo_redo_state()

    def _update_undo_redo_state(self):
        self._undo_action.setEnabled(self._command_history.can_undo)
        self._redo_action.setEnabled(self._command_history.can_redo)

    def _execute_command(self, command):
        """コマンドを実行し、UIを更新する"""
        self._command_history.execute(command)
        self._document.document_changed.emit()
        self._update_undo_redo_state()
        self._update_title()

    # ─── ページ編集 ────────────────────────────────────────

    def _on_delete_page(self):
        if not self._document.is_open or self._document.page_count <= 1:
            QMessageBox.warning(self, "警告", "最後の1ページは削除できません。")
            return
        page_num = self._document.current_page
        ret = QMessageBox.question(
            self, "確認",
            f"ページ {page_num + 1} を削除しますか？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ret == QMessageBox.StandardButton.Yes:
            cmd = DeletePageCommand(self._document, page_num)
            self._execute_command(cmd)
            if page_num >= self._document.page_count:
                self._document.current_page = self._document.page_count - 1

    def _on_rotate_page(self, angle: int):
        if not self._document.is_open:
            return
        cmd = RotatePageCommand(self._document, self._document.current_page, angle)
        self._execute_command(cmd)

    def _on_insert_blank_page(self):
        if not self._document.is_open:
            return
        at = self._document.current_page + 1
        cmd = InsertBlankPageCommand(self._document, at)
        self._execute_command(cmd)
        self._document.current_page = at

    # ─── ツール（結合・分割）──────────────────────────────

    def _on_merge(self):
        dialog = MergeDialog(self)
        dialog.exec()

    def _on_split(self):
        file_path = self._document.file_path if self._document.is_open else ""
        page_count = self._document.page_count if self._document.is_open else 0
        dialog = SplitDialog(file_path, page_count, self)
        dialog.exec()

    # ─── 署名・スタンプ・注釈 ──────────────────────────

    def _on_signature(self):
        if not self._document.is_open:
            QMessageBox.warning(self, "警告", "PDFファイルを開いてください。")
            return
        dialog = SignatureDialog(self)
        dialog.signature_ready.connect(self._apply_signature)
        dialog.exec()

    def _apply_signature(self, image_bytes: bytes, width: float, height: float):
        if not self._document.is_open:
            return
        page_num = self._document.current_page
        page_w, page_h = self._document.get_page_size(page_num)
        x = (page_w - width) / 2
        y = page_h - height - 50
        try:
            apply_signature_from_bytes(
                self._document.fitz_doc, page_num, image_bytes, x, y, width, height
            )
            self._document.is_modified = True
            self._document.document_changed.emit()
            self._update_title()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"署名の配置に失敗しました:\n{e}")

    def _on_stamp(self):
        if not self._document.is_open:
            QMessageBox.warning(self, "警告", "PDFファイルを開いてください。")
            return
        dialog = StampDialog(self)
        dialog.stamp_ready.connect(self._apply_stamp)
        dialog.exec()

    def _apply_stamp(self, image_bytes: bytes, width: float, height: float, opacity: float):
        if not self._document.is_open:
            return
        page_num = self._document.current_page
        page_w, page_h = self._document.get_page_size(page_num)
        x = (page_w - width) / 2
        y = (page_h - height) / 2
        try:
            apply_stamp_to_page(
                self._document.fitz_doc, page_num, image_bytes, x, y, width, height, opacity
            )
            self._document.is_modified = True
            self._document.document_changed.emit()
            self._update_title()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"スタンプの配置に失敗しました:\n{e}")

    def _on_annotation_created(self, ann: AnnotationData):
        if not self._document.is_open:
            return
        try:
            apply_annotation(self._document.fitz_doc, ann)
            self._document.is_modified = True
            self._document.document_changed.emit()
            self._update_title()
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"注釈の追加に失敗しました:\n{e}")

    # ─── 透かし・セキュリティ・変換 ──────────────────────

    def _on_watermark(self):
        if not self._document.is_open:
            QMessageBox.warning(self, "警告", "PDFファイルを開いてください。")
            return
        dialog = WatermarkDialog(self)
        dialog.watermark_text_ready.connect(self._apply_text_watermark)
        dialog.watermark_image_ready.connect(self._apply_image_watermark)
        dialog.exec()

    def _apply_text_watermark(self, text, font_size, color, rotation, opacity):
        if not self._document.is_open:
            return
        try:
            add_watermark_text(
                self._document.fitz_doc, text,
                font_size=font_size, color=color,
                rotation=rotation, opacity=opacity,
            )
            self._document.is_modified = True
            self._document.document_changed.emit()
            self._update_title()
            QMessageBox.information(self, "完了", "テキスト透かしを適用しました。")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"透かしの適用に失敗しました:\n{e}")

    def _apply_image_watermark(self, image_path, opacity):
        if not self._document.is_open:
            return
        try:
            add_watermark_image(
                self._document.fitz_doc, image_path, opacity=opacity,
            )
            self._document.is_modified = True
            self._document.document_changed.emit()
            self._update_title()
            QMessageBox.information(self, "完了", "画像透かしを適用しました。")
        except Exception as e:
            QMessageBox.critical(self, "エラー", f"透かしの適用に失敗しました:\n{e}")

    def _on_security(self):
        file_path = self._document.file_path if self._document.is_open else ""
        dialog = SecurityDialog(file_path, self)
        dialog.exec()

    def _on_converter(self):
        file_path = self._document.file_path if self._document.is_open else ""
        page_count = self._document.page_count if self._document.is_open else 0
        current_page = self._document.current_page if self._document.is_open else 0
        dialog = ConverterDialog(file_path, page_count, current_page, self)
        dialog.exec()

    # ─── バッチ処理 ──────────────────────────────────────

    def _on_batch(self):
        dialog = BatchDialog(self)
        dialog.exec()

    # ─── テーマ ────────────────────────────────────────────

    def _set_theme(self, theme: str):
        apply_theme(theme)
        self._config.set("theme", theme)
        self._config.save()
        self._theme_light_action.setChecked(theme == "light")
        self._theme_dark_action.setChecked(theme == "dark")

    # ─── ヘルプ ────────────────────────────────────────────

    def _on_about(self):
        QMessageBox.about(
            self,
            "PDF Editorについて",
            "<h3>Python PDF Editor</h3>"
            "<p>PythonベースのPDF編集ツール</p>"
            "<p>PySide6 + PyMuPDF</p>",
        )
