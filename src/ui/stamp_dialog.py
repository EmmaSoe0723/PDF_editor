"""スタンプダイアログ — 定型/日付/カスタム/画像スタンプ"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap, QImage, QColor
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
    QGroupBox,
    QSlider,
    QSpinBox,
    QFormLayout,
    QLineEdit,
    QComboBox,
    QColorDialog,
    QAbstractItemView,
)

from src.core.stamp import (
    PRESET_STAMPS,
    generate_text_stamp_image,
    generate_date_stamp_image,
)


class StampDialog(QDialog):
    """スタンプダイアログ"""

    stamp_ready = Signal(bytes, float, float, float)  # image_bytes, width, height, opacity

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("スタンプ")
        self.setMinimumSize(520, 500)
        self._selected_color = (200, 0, 0)
        self._selected_image_bytes: bytes | None = None
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        tabs = QTabWidget()

        # タブ1: 定型スタンプ
        preset_tab = QWidget()
        preset_layout = QVBoxLayout(preset_tab)
        preset_layout.addWidget(QLabel("スタンプを選択してください:"))

        self._preset_list = QListWidget()
        self._preset_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        for key, info in PRESET_STAMPS.items():
            item = QListWidgetItem(info["text"])
            item.setData(Qt.ItemDataRole.UserRole, key)
            self._preset_list.addItem(item)
        self._preset_list.currentRowChanged.connect(self._preview_preset)
        preset_layout.addWidget(self._preset_list)

        self._preset_preview = QLabel()
        self._preset_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preset_preview.setFixedHeight(80)
        self._preset_preview.setStyleSheet("border: 1px solid gray; background: white;")
        preset_layout.addWidget(self._preset_preview)

        use_preset_btn = QPushButton("このスタンプを使用")
        use_preset_btn.clicked.connect(self._use_preset)
        preset_layout.addWidget(use_preset_btn, alignment=Qt.AlignmentFlag.AlignRight)
        tabs.addTab(preset_tab, "定型スタンプ")

        # タブ2: 日付スタンプ
        date_tab = QWidget()
        date_layout = QVBoxLayout(date_tab)
        date_form = QFormLayout()
        self._date_prefix = QLineEdit()
        self._date_prefix.setPlaceholderText("例: 受付日: ")
        date_form.addRow("接頭辞:", self._date_prefix)
        date_layout.addLayout(date_form)

        self._date_preview = QLabel()
        self._date_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._date_preview.setFixedHeight(80)
        self._date_preview.setStyleSheet("border: 1px solid gray; background: white;")
        date_layout.addWidget(self._date_preview)

        date_btn_layout = QHBoxLayout()
        preview_date_btn = QPushButton("プレビュー")
        preview_date_btn.clicked.connect(self._preview_date)
        date_btn_layout.addWidget(preview_date_btn)
        date_btn_layout.addStretch()
        use_date_btn = QPushButton("このスタンプを使用")
        use_date_btn.clicked.connect(self._use_date)
        date_btn_layout.addWidget(use_date_btn)
        date_layout.addLayout(date_btn_layout)
        tabs.addTab(date_tab, "日付スタンプ")

        # タブ3: カスタムスタンプ
        custom_tab = QWidget()
        custom_layout = QVBoxLayout(custom_tab)
        custom_form = QFormLayout()

        self._custom_text = QLineEdit()
        self._custom_text.setPlaceholderText("スタンプテキスト")
        custom_form.addRow("テキスト:", self._custom_text)

        self._custom_font_size = QSpinBox()
        self._custom_font_size.setRange(12, 120)
        self._custom_font_size.setValue(48)
        custom_form.addRow("フォントサイズ:", self._custom_font_size)

        color_layout = QHBoxLayout()
        self._color_label = QLabel()
        self._color_label.setFixedSize(30, 30)
        self._update_color_label()
        color_layout.addWidget(self._color_label)
        color_btn = QPushButton("色を選択...")
        color_btn.clicked.connect(self._pick_color)
        color_layout.addWidget(color_btn)
        color_layout.addStretch()
        custom_form.addRow("色:", color_layout)

        custom_layout.addLayout(custom_form)

        self._custom_preview = QLabel()
        self._custom_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._custom_preview.setFixedHeight(80)
        self._custom_preview.setStyleSheet("border: 1px solid gray; background: white;")
        custom_layout.addWidget(self._custom_preview)

        custom_btn_layout = QHBoxLayout()
        preview_custom_btn = QPushButton("プレビュー")
        preview_custom_btn.clicked.connect(self._preview_custom)
        custom_btn_layout.addWidget(preview_custom_btn)
        custom_btn_layout.addStretch()
        use_custom_btn = QPushButton("このスタンプを使用")
        use_custom_btn.clicked.connect(self._use_custom)
        custom_btn_layout.addWidget(use_custom_btn)
        custom_layout.addLayout(custom_btn_layout)
        tabs.addTab(custom_tab, "カスタム")

        # タブ4: 画像スタンプ
        image_tab = QWidget()
        image_layout = QVBoxLayout(image_tab)
        self._stamp_image_preview = QLabel("画像を選択してください")
        self._stamp_image_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._stamp_image_preview.setFixedHeight(150)
        self._stamp_image_preview.setStyleSheet("border: 1px dashed gray;")
        image_layout.addWidget(self._stamp_image_preview)

        img_btn_layout = QHBoxLayout()
        browse_btn = QPushButton("画像を選択...")
        browse_btn.clicked.connect(self._browse_stamp_image)
        img_btn_layout.addWidget(browse_btn)
        img_btn_layout.addStretch()
        use_img_btn = QPushButton("このスタンプを使用")
        use_img_btn.clicked.connect(self._use_image_stamp)
        img_btn_layout.addWidget(use_img_btn)
        image_layout.addLayout(img_btn_layout)
        tabs.addTab(image_tab, "画像スタンプ")

        layout.addWidget(tabs)

        # 共通設定: サイズ・透過度
        settings_group = QGroupBox("配置設定")
        settings_layout = QFormLayout()

        self._stamp_width = QSpinBox()
        self._stamp_width.setRange(20, 600)
        self._stamp_width.setValue(200)
        self._stamp_width.setSuffix(" pt")
        settings_layout.addRow("幅:", self._stamp_width)

        self._stamp_height = QSpinBox()
        self._stamp_height.setRange(10, 400)
        self._stamp_height.setValue(80)
        self._stamp_height.setSuffix(" pt")
        settings_layout.addRow("高さ:", self._stamp_height)

        opacity_layout = QHBoxLayout()
        self._opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self._opacity_slider.setRange(10, 100)
        self._opacity_slider.setValue(80)
        self._opacity_label = QLabel("80%")
        self._opacity_slider.valueChanged.connect(
            lambda v: self._opacity_label.setText(f"{v}%")
        )
        opacity_layout.addWidget(self._opacity_slider)
        opacity_layout.addWidget(self._opacity_label)
        settings_layout.addRow("透過度:", opacity_layout)

        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)

        # 閉じるボタン
        close_layout = QHBoxLayout()
        close_layout.addStretch()
        cancel_btn = QPushButton("キャンセル")
        cancel_btn.clicked.connect(self.reject)
        close_layout.addWidget(cancel_btn)
        layout.addLayout(close_layout)

    def _update_color_label(self):
        r, g, b = self._selected_color
        self._color_label.setStyleSheet(
            f"background-color: rgb({r},{g},{b}); border: 1px solid black;"
        )

    def _pick_color(self):
        r, g, b = self._selected_color
        color = QColorDialog.getColor(QColor(r, g, b), self, "スタンプの色を選択")
        if color.isValid():
            self._selected_color = (color.red(), color.green(), color.blue())
            self._update_color_label()

    def _bytes_to_pixmap(self, data: bytes, max_h: int = 70) -> QPixmap:
        img = QImage()
        img.loadFromData(data)
        pm = QPixmap.fromImage(img)
        if pm.height() > max_h:
            pm = pm.scaledToHeight(max_h, Qt.TransformationMode.SmoothTransformation)
        return pm

    def _emit_stamp(self, image_bytes: bytes):
        self.stamp_ready.emit(
            image_bytes,
            float(self._stamp_width.value()),
            float(self._stamp_height.value()),
            self._opacity_slider.value() / 100.0,
        )
        self.accept()

    # ── 定型スタンプ ──
    def _preview_preset(self, row: int):
        item = self._preset_list.item(row)
        if item is None:
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        info = PRESET_STAMPS[key]
        data = generate_text_stamp_image(info["text"], info["color"], info["border"])
        self._preset_preview.setPixmap(self._bytes_to_pixmap(data))

    def _use_preset(self):
        item = self._preset_list.currentItem()
        if item is None:
            QMessageBox.warning(self, "警告", "スタンプを選択してください。")
            return
        key = item.data(Qt.ItemDataRole.UserRole)
        info = PRESET_STAMPS[key]
        data = generate_text_stamp_image(info["text"], info["color"], info["border"])
        self._emit_stamp(data)

    # ── 日付スタンプ ──
    def _preview_date(self):
        data = generate_date_stamp_image(prefix=self._date_prefix.text())
        self._date_preview.setPixmap(self._bytes_to_pixmap(data))

    def _use_date(self):
        data = generate_date_stamp_image(prefix=self._date_prefix.text())
        self._emit_stamp(data)

    # ── カスタムスタンプ ──
    def _preview_custom(self):
        text = self._custom_text.text().strip()
        if not text:
            return
        data = generate_text_stamp_image(
            text, self._selected_color, self._selected_color, self._custom_font_size.value()
        )
        self._custom_preview.setPixmap(self._bytes_to_pixmap(data))

    def _use_custom(self):
        text = self._custom_text.text().strip()
        if not text:
            QMessageBox.warning(self, "警告", "テキストを入力してください。")
            return
        data = generate_text_stamp_image(
            text, self._selected_color, self._selected_color, self._custom_font_size.value()
        )
        self._emit_stamp(data)

    # ── 画像スタンプ ──
    def _browse_stamp_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "スタンプ画像を選択", "", "Images (*.png *.jpg *.jpeg *.bmp)"
        )
        if path:
            pm = QPixmap(path)
            if pm.isNull():
                QMessageBox.warning(self, "エラー", "画像を読み込めませんでした。")
                return
            self._stamp_image_preview.setPixmap(
                pm.scaled(400, 140, Qt.AspectRatioMode.KeepAspectRatio,
                          Qt.TransformationMode.SmoothTransformation)
            )
            with open(path, "rb") as f:
                self._selected_image_bytes = f.read()

    def _use_image_stamp(self):
        if self._selected_image_bytes is None:
            QMessageBox.warning(self, "警告", "画像を選択してください。")
            return
        self._emit_stamp(self._selected_image_bytes)
