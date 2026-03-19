"""透かし（ウォーターマーク）ダイアログ"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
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
    QSpinBox,
    QSlider,
    QColorDialog,
)


class WatermarkDialog(QDialog):
    """透かし設定ダイアログ"""

    watermark_text_ready = Signal(str, float, tuple, float, float)  # text, font_size, color_rgb, rotation, opacity
    watermark_image_ready = Signal(str, float)  # image_path, opacity

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("透かし（ウォーターマーク）")
        self.setMinimumSize(450, 380)
        self._color = (0.8, 0.8, 0.8)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        tabs = QTabWidget()

        # タブ1: テキスト透かし
        text_tab = QWidget()
        text_layout = QVBoxLayout(text_tab)
        form = QFormLayout()

        self._wm_text = QLineEdit()
        self._wm_text.setPlaceholderText("例: CONFIDENTIAL")
        form.addRow("テキスト:", self._wm_text)

        self._wm_font_size = QSpinBox()
        self._wm_font_size.setRange(12, 200)
        self._wm_font_size.setValue(60)
        form.addRow("フォントサイズ:", self._wm_font_size)

        self._wm_rotation = QSpinBox()
        self._wm_rotation.setRange(-180, 180)
        self._wm_rotation.setValue(45)
        self._wm_rotation.setSuffix("°")
        form.addRow("回転角度:", self._wm_rotation)

        color_layout = QHBoxLayout()
        self._color_label = QLabel()
        self._color_label.setFixedSize(30, 30)
        self._update_color_label()
        color_layout.addWidget(self._color_label)
        color_btn = QPushButton("色を選択...")
        color_btn.clicked.connect(self._pick_color)
        color_layout.addWidget(color_btn)
        color_layout.addStretch()
        form.addRow("色:", color_layout)

        opacity_layout = QHBoxLayout()
        self._text_opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self._text_opacity_slider.setRange(5, 100)
        self._text_opacity_slider.setValue(30)
        self._text_opacity_label = QLabel("30%")
        self._text_opacity_slider.valueChanged.connect(
            lambda v: self._text_opacity_label.setText(f"{v}%")
        )
        opacity_layout.addWidget(self._text_opacity_slider)
        opacity_layout.addWidget(self._text_opacity_label)
        form.addRow("透過度:", opacity_layout)

        text_layout.addLayout(form)

        text_btn = QPushButton("テキスト透かしを適用")
        text_btn.clicked.connect(self._apply_text_watermark)
        text_layout.addWidget(text_btn, alignment=Qt.AlignmentFlag.AlignRight)
        text_layout.addStretch()
        tabs.addTab(text_tab, "テキスト透かし")

        # タブ2: 画像透かし
        image_tab = QWidget()
        image_layout = QVBoxLayout(image_tab)

        self._wm_image_label = QLabel("画像を選択してください")
        self._wm_image_label.setWordWrap(True)
        image_layout.addWidget(self._wm_image_label)

        browse_btn = QPushButton("画像を選択...")
        browse_btn.clicked.connect(self._browse_image)
        image_layout.addWidget(browse_btn)

        img_opacity_form = QFormLayout()
        img_opacity_layout = QHBoxLayout()
        self._img_opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self._img_opacity_slider.setRange(5, 100)
        self._img_opacity_slider.setValue(30)
        self._img_opacity_label = QLabel("30%")
        self._img_opacity_slider.valueChanged.connect(
            lambda v: self._img_opacity_label.setText(f"{v}%")
        )
        img_opacity_layout.addWidget(self._img_opacity_slider)
        img_opacity_layout.addWidget(self._img_opacity_label)
        img_opacity_form.addRow("透過度:", img_opacity_layout)
        image_layout.addLayout(img_opacity_form)

        img_btn = QPushButton("画像透かしを適用")
        img_btn.clicked.connect(self._apply_image_watermark)
        image_layout.addWidget(img_btn, alignment=Qt.AlignmentFlag.AlignRight)
        image_layout.addStretch()
        tabs.addTab(image_tab, "画像透かし")

        layout.addWidget(tabs)

        close_layout = QHBoxLayout()
        close_layout.addStretch()
        cancel_btn = QPushButton("閉じる")
        cancel_btn.clicked.connect(self.reject)
        close_layout.addWidget(cancel_btn)
        layout.addLayout(close_layout)

    def _update_color_label(self):
        r, g, b = self._color
        ri, gi, bi = int(r * 255), int(g * 255), int(b * 255)
        self._color_label.setStyleSheet(
            f"background-color: rgb({ri},{gi},{bi}); border: 1px solid black;"
        )

    def _pick_color(self):
        r, g, b = self._color
        color = QColorDialog.getColor(
            QColor(int(r * 255), int(g * 255), int(b * 255)), self, "透かしの色"
        )
        if color.isValid():
            self._color = (color.redF(), color.greenF(), color.blueF())
            self._update_color_label()

    def _apply_text_watermark(self):
        text = self._wm_text.text().strip()
        if not text:
            QMessageBox.warning(self, "警告", "テキストを入力してください。")
            return
        self.watermark_text_ready.emit(
            text,
            float(self._wm_font_size.value()),
            self._color,
            float(self._wm_rotation.value()),
            self._text_opacity_slider.value() / 100.0,
        )
        self.accept()

    def _browse_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "透かし画像を選択", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if path:
            self._wm_image_label.setText(path)

    def _apply_image_watermark(self):
        path = self._wm_image_label.text()
        if not path or path == "画像を選択してください":
            QMessageBox.warning(self, "警告", "画像を選択してください。")
            return
        self.watermark_image_ready.emit(
            path,
            self._img_opacity_slider.value() / 100.0,
        )
        self.accept()
