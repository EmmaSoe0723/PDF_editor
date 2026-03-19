from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QToolBar,
    QWidget,
    QHBoxLayout,
    QSpinBox,
    QLabel,
    QComboBox,
)
from PySide6.QtGui import QAction


class NavigationToolbar(QToolBar):
    """ページナビゲーション用ツールバー"""

    page_requested = Signal(int)
    zoom_in_requested = Signal()
    zoom_out_requested = Signal()
    zoom_fit_width_requested = Signal()
    zoom_fit_page_requested = Signal()
    spread_toggled = Signal(bool)

    def __init__(self, parent=None):
        super().__init__("ナビゲーション", parent)
        self.setMovable(False)
        self._page_count = 0

        # 前のページ
        self._prev_action = QAction("◀ 前ページ", self)
        self._prev_action.setShortcut("Left")
        self._prev_action.triggered.connect(self._go_prev)
        self.addAction(self._prev_action)

        # ページ番号スピンボックス
        self._page_spin = QSpinBox()
        self._page_spin.setMinimum(1)
        self._page_spin.setMaximum(1)
        self._page_spin.setPrefix("ページ ")
        self._page_spin.setFixedWidth(120)
        self._page_spin.valueChanged.connect(lambda v: self.page_requested.emit(v - 1))
        self.addWidget(self._page_spin)

        self._page_total_label = QLabel(" / 0")
        self.addWidget(self._page_total_label)

        # 次のページ
        self._next_action = QAction("次ページ ▶", self)
        self._next_action.setShortcut("Right")
        self._next_action.triggered.connect(self._go_next)
        self.addAction(self._next_action)

        self.addSeparator()

        # ズーム
        self._zoom_out_action = QAction("🔍−", self)
        self._zoom_out_action.setToolTip("ズームアウト")
        self._zoom_out_action.setShortcut("Ctrl+-")
        self._zoom_out_action.triggered.connect(self.zoom_out_requested)
        self.addAction(self._zoom_out_action)

        self._zoom_label = QLabel(" 100% ")
        self._zoom_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._zoom_label.setFixedWidth(60)
        self.addWidget(self._zoom_label)

        self._zoom_in_action = QAction("🔍+", self)
        self._zoom_in_action.setToolTip("ズームイン")
        self._zoom_in_action.setShortcut("Ctrl+=")
        self._zoom_in_action.triggered.connect(self.zoom_in_requested)
        self.addAction(self._zoom_in_action)

        self._fit_width_action = QAction("幅に合わせる", self)
        self._fit_width_action.triggered.connect(self.zoom_fit_width_requested)
        self.addAction(self._fit_width_action)

        self._fit_page_action = QAction("ページに合わせる", self)
        self._fit_page_action.triggered.connect(self.zoom_fit_page_requested)
        self.addAction(self._fit_page_action)

        self.addSeparator()

        # 見開き表示トグル
        self._spread_action = QAction("見開き表示", self)
        self._spread_action.setCheckable(True)
        self._spread_action.toggled.connect(self.spread_toggled)
        self.addAction(self._spread_action)

    def update_page_info(self, current_page: int, page_count: int):
        self._page_count = page_count
        self._page_spin.blockSignals(True)
        self._page_spin.setMaximum(max(1, page_count))
        self._page_spin.setValue(current_page + 1)
        self._page_spin.blockSignals(False)
        self._page_total_label.setText(f" / {page_count}")

    def update_zoom(self, zoom: float):
        self._zoom_label.setText(f" {zoom * 100:.0f}% ")

    def _go_prev(self):
        current = self._page_spin.value() - 1
        if current > 0:
            self.page_requested.emit(current - 1)

    def _go_next(self):
        current = self._page_spin.value() - 1
        if current < self._page_count - 1:
            self.page_requested.emit(current + 1)
