"""署名ダイアログ — 手書き署名描画 / 画像署名 / テンプレート管理"""

import io
from PySide6.QtCore import Qt, QPoint, QSize, Signal
from PySide6.QtGui import QPainter, QPen, QImage, QPixmap, QColor, QMouseEvent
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
    QListWidget,
    QListWidgetItem,
    QInputDialog,
    QGroupBox,
    QSlider,
    QSpinBox,
    QFormLayout,
    QAbstractItemView,
)

from src.core.signature import (
    save_signature_template,
    load_signature_templates,
    delete_signature_template,
)


class DrawCanvas(QWidget):
    """手書き署名を描画するキャンバス"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(500, 200)
        self._image = QImage(500, 200, QImage.Format.Format_ARGB32)
        self._image.fill(Qt.GlobalColor.white)
        self._last_point = QPoint()
        self._drawing = False
        self._pen_width = 3
        self._pen_color = QColor(0, 0, 0)

    def clear(self):
        self._image.fill(Qt.GlobalColor.white)
        self.update()

    def get_image_bytes(self) -> bytes:
        """描画内容をPNGバイト列として取得する"""
        buf = io.BytesIO()
        ba = self._image_to_bytes()
        return ba

    def _image_to_bytes(self) -> bytes:
        from PySide6.QtCore import QBuffer, QIODevice
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        self._image.save(buffer, "PNG")
        return bytes(buffer.data())

    def get_pixmap(self) -> QPixmap:
        return QPixmap.fromImage(self._image)

    def is_blank(self) -> bool:
        ref = QImage(self._image.size(), QImage.Format.Format_ARGB32)
        ref.fill(Qt.GlobalColor.white)
        return self._image == ref

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drawing = True
            self._last_point = event.position().toPoint()

    def mouseMoveEvent(self, event: QMouseEvent):
        if self._drawing:
            painter = QPainter(self._image)
            pen = QPen(self._pen_color, self._pen_width, Qt.PenStyle.SolidLine,
                       Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)
            current = event.position().toPoint()
            painter.drawLine(self._last_point, current)
            painter.end()
            self._last_point = current
            self.update()

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drawing = False

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.drawImage(0, 0, self._image)
        painter.setPen(QPen(Qt.GlobalColor.gray, 1, Qt.PenStyle.DashLine))
        painter.drawRect(0, 0, self.width() - 1, self.height() - 1)


class SignatureDialog(QDialog):
    """署名ダイアログ"""

    signature_ready = Signal(bytes, float, float)  # image_bytes, width, height

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("署名")
        self.setMinimumSize(560, 450)
        self._selected_image_bytes: bytes | None = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        tabs = QTabWidget()

        # タブ1: 手書き署名
        draw_tab = QWidget()
        draw_layout = QVBoxLayout(draw_tab)
        draw_layout.addWidget(QLabel("マウスで署名を描画してください:"))
        self._canvas = DrawCanvas()
        draw_layout.addWidget(self._canvas)

        draw_btn_layout = QHBoxLayout()
        clear_btn = QPushButton("クリア")
        clear_btn.clicked.connect(self._canvas.clear)
        draw_btn_layout.addWidget(clear_btn)

        save_template_btn = QPushButton("テンプレートに保存")
        save_template_btn.clicked.connect(self._save_draw_as_template)
        draw_btn_layout.addWidget(save_template_btn)

        draw_btn_layout.addStretch()

        use_draw_btn = QPushButton("この署名を使用")
        use_draw_btn.clicked.connect(self._use_drawn_signature)
        draw_btn_layout.addWidget(use_draw_btn)

        draw_layout.addLayout(draw_btn_layout)
        tabs.addTab(draw_tab, "手書き署名")

        # タブ2: 画像署名
        image_tab = QWidget()
        image_layout = QVBoxLayout(image_tab)

        self._image_preview = QLabel("画像を選択してください")
        self._image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._image_preview.setFixedHeight(200)
        self._image_preview.setStyleSheet("border: 1px dashed gray;")
        image_layout.addWidget(self._image_preview)

        img_btn_layout = QHBoxLayout()
        browse_btn = QPushButton("画像を選択...")
        browse_btn.clicked.connect(self._browse_image)
        img_btn_layout.addWidget(browse_btn)
        img_btn_layout.addStretch()

        use_img_btn = QPushButton("この画像を使用")
        use_img_btn.clicked.connect(self._use_image_signature)
        img_btn_layout.addWidget(use_img_btn)

        image_layout.addLayout(img_btn_layout)
        tabs.addTab(image_tab, "画像署名")

        # タブ3: テンプレート
        template_tab = QWidget()
        template_layout = QVBoxLayout(template_tab)

        self._template_list = QListWidget()
        self._template_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        template_layout.addWidget(self._template_list)

        tmpl_btn_layout = QHBoxLayout()
        refresh_btn = QPushButton("更新")
        refresh_btn.clicked.connect(self._load_templates)
        tmpl_btn_layout.addWidget(refresh_btn)

        delete_btn = QPushButton("削除")
        delete_btn.clicked.connect(self._delete_template)
        tmpl_btn_layout.addWidget(delete_btn)

        tmpl_btn_layout.addStretch()

        use_tmpl_btn = QPushButton("この署名を使用")
        use_tmpl_btn.clicked.connect(self._use_template_signature)
        tmpl_btn_layout.addWidget(use_tmpl_btn)

        template_layout.addLayout(tmpl_btn_layout)
        tabs.addTab(template_tab, "テンプレート")

        layout.addWidget(tabs)

        # サイズ設定
        size_group = QGroupBox("配置サイズ")
        size_layout = QFormLayout()
        self._width_spin = QSpinBox()
        self._width_spin.setRange(20, 500)
        self._width_spin.setValue(150)
        self._width_spin.setSuffix(" pt")
        size_layout.addRow("幅:", self._width_spin)

        self._height_spin = QSpinBox()
        self._height_spin.setRange(10, 300)
        self._height_spin.setValue(60)
        self._height_spin.setSuffix(" pt")
        size_layout.addRow("高さ:", self._height_spin)
        size_group.setLayout(size_layout)
        layout.addWidget(size_group)

        # 閉じるボタン
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        cancel_btn = QPushButton("キャンセル")
        cancel_btn.clicked.connect(self.reject)
        close_layout.addWidget(cancel_btn)
        layout.addLayout(close_layout)

        self._load_templates()

    def _save_draw_as_template(self):
        if self._canvas.is_blank():
            QMessageBox.warning(self, "警告", "署名を描画してください。")
            return
        name, ok = QInputDialog.getText(self, "テンプレート保存", "テンプレート名:")
        if ok and name:
            image_bytes = self._canvas._image_to_bytes()
            save_signature_template(name, image_bytes)
            self._load_templates()
            QMessageBox.information(self, "完了", f"テンプレート「{name}」を保存しました。")

    def _use_drawn_signature(self):
        if self._canvas.is_blank():
            QMessageBox.warning(self, "警告", "署名を描画してください。")
            return
        image_bytes = self._canvas._image_to_bytes()
        self.signature_ready.emit(
            image_bytes,
            float(self._width_spin.value()),
            float(self._height_spin.value()),
        )
        self.accept()

    def _browse_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "署名画像を選択", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if path:
            pixmap = QPixmap(path)
            if pixmap.isNull():
                QMessageBox.warning(self, "エラー", "画像を読み込めませんでした。")
                return
            self._image_preview.setPixmap(
                pixmap.scaled(400, 180, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            )
            with open(path, "rb") as f:
                self._selected_image_bytes = f.read()

    def _use_image_signature(self):
        if self._selected_image_bytes is None:
            QMessageBox.warning(self, "警告", "画像を選択してください。")
            return
        self.signature_ready.emit(
            self._selected_image_bytes,
            float(self._width_spin.value()),
            float(self._height_spin.value()),
        )
        self.accept()

    def _load_templates(self):
        self._template_list.clear()
        templates = load_signature_templates()
        for tmpl in templates:
            item = QListWidgetItem(tmpl["name"])
            item.setData(Qt.ItemDataRole.UserRole, tmpl["path"])
            self._template_list.addItem(item)

    def _delete_template(self):
        item = self._template_list.currentItem()
        if item is None:
            return
        name = item.text()
        ret = QMessageBox.question(
            self, "確認", f"テンプレート「{name}」を削除しますか？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if ret == QMessageBox.StandardButton.Yes:
            delete_signature_template(name)
            self._load_templates()

    def _use_template_signature(self):
        item = self._template_list.currentItem()
        if item is None:
            QMessageBox.warning(self, "警告", "テンプレートを選択してください。")
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        with open(path, "rb") as f:
            image_bytes = f.read()
        self.signature_ready.emit(
            image_bytes,
            float(self._width_spin.value()),
            float(self._height_spin.value()),
        )
        self.accept()
