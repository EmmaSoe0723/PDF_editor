"""注釈ツールバー — マークアップツールの選択・設定"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QColor
from PySide6.QtWidgets import (
    QToolBar,
    QColorDialog,
    QSpinBox,
    QLabel,
    QWidget,
    QHBoxLayout,
    QPushButton,
    QSlider,
)


class AnnotationMode:
    NONE = "none"
    TEXT_NOTE = "text_note"
    HIGHLIGHT = "highlight"
    UNDERLINE = "underline"
    STRIKEOUT = "strikeout"
    RECT = "rect"
    CIRCLE = "circle"
    ARROW = "arrow"
    FREEHAND = "freehand"
    TEXT_ADD = "text_add"


class AnnotationToolbar(QToolBar):
    """注釈ツール選択ツールバー"""

    mode_changed = Signal(str)
    color_changed = Signal(str)
    stroke_width_changed = Signal(float)
    opacity_changed = Signal(float)

    def __init__(self, parent=None):
        super().__init__("注釈ツール", parent)
        self.setMovable(False)
        self._current_mode = AnnotationMode.NONE
        self._current_color = "#FF0000"

        # 選択モード（注釈なし）
        self._select_action = QAction("選択", self)
        self._select_action.setCheckable(True)
        self._select_action.setChecked(True)
        self._select_action.triggered.connect(lambda: self._set_mode(AnnotationMode.NONE))
        self.addAction(self._select_action)

        self.addSeparator()

        # テキスト注釈
        self._text_note_action = QAction("💬 コメント", self)
        self._text_note_action.setCheckable(True)
        self._text_note_action.triggered.connect(lambda: self._set_mode(AnnotationMode.TEXT_NOTE))
        self.addAction(self._text_note_action)

        # テキスト追加
        self._text_add_action = QAction("T テキスト", self)
        self._text_add_action.setCheckable(True)
        self._text_add_action.triggered.connect(lambda: self._set_mode(AnnotationMode.TEXT_ADD))
        self.addAction(self._text_add_action)

        self.addSeparator()

        # ハイライト
        self._highlight_action = QAction("■ ハイライト", self)
        self._highlight_action.setCheckable(True)
        self._highlight_action.triggered.connect(lambda: self._set_mode(AnnotationMode.HIGHLIGHT))
        self.addAction(self._highlight_action)

        # 下線
        self._underline_action = QAction("U 下線", self)
        self._underline_action.setCheckable(True)
        self._underline_action.triggered.connect(lambda: self._set_mode(AnnotationMode.UNDERLINE))
        self.addAction(self._underline_action)

        # 取り消し線
        self._strikeout_action = QAction("S 取消線", self)
        self._strikeout_action.setCheckable(True)
        self._strikeout_action.triggered.connect(lambda: self._set_mode(AnnotationMode.STRIKEOUT))
        self.addAction(self._strikeout_action)

        self.addSeparator()

        # 図形
        self._rect_action = QAction("□ 矩形", self)
        self._rect_action.setCheckable(True)
        self._rect_action.triggered.connect(lambda: self._set_mode(AnnotationMode.RECT))
        self.addAction(self._rect_action)

        self._circle_action = QAction("○ 円", self)
        self._circle_action.setCheckable(True)
        self._circle_action.triggered.connect(lambda: self._set_mode(AnnotationMode.CIRCLE))
        self.addAction(self._circle_action)

        self._arrow_action = QAction("→ 矢印", self)
        self._arrow_action.setCheckable(True)
        self._arrow_action.triggered.connect(lambda: self._set_mode(AnnotationMode.ARROW))
        self.addAction(self._arrow_action)

        # フリーハンド
        self._freehand_action = QAction("✏ フリーハンド", self)
        self._freehand_action.setCheckable(True)
        self._freehand_action.triggered.connect(lambda: self._set_mode(AnnotationMode.FREEHAND))
        self.addAction(self._freehand_action)

        self.addSeparator()

        # 色選択
        self._color_btn = QPushButton()
        self._color_btn.setFixedSize(28, 28)
        self._color_btn.setToolTip("注釈の色")
        self._update_color_btn()
        self._color_btn.clicked.connect(self._pick_color)
        self.addWidget(self._color_btn)

        # 線幅
        self.addWidget(QLabel(" 線幅:"))
        self._stroke_spin = QSpinBox()
        self._stroke_spin.setRange(1, 20)
        self._stroke_spin.setValue(2)
        self._stroke_spin.valueChanged.connect(
            lambda v: self.stroke_width_changed.emit(float(v))
        )
        self.addWidget(self._stroke_spin)

        self._all_actions = [
            self._select_action,
            self._text_note_action,
            self._text_add_action,
            self._highlight_action,
            self._underline_action,
            self._strikeout_action,
            self._rect_action,
            self._circle_action,
            self._arrow_action,
            self._freehand_action,
        ]

    @property
    def current_mode(self) -> str:
        return self._current_mode

    @property
    def current_color(self) -> str:
        return self._current_color

    @property
    def current_stroke_width(self) -> float:
        return float(self._stroke_spin.value())

    def _set_mode(self, mode: str):
        self._current_mode = mode
        for action in self._all_actions:
            action.setChecked(False)
        action_map = {
            AnnotationMode.NONE: self._select_action,
            AnnotationMode.TEXT_NOTE: self._text_note_action,
            AnnotationMode.TEXT_ADD: self._text_add_action,
            AnnotationMode.HIGHLIGHT: self._highlight_action,
            AnnotationMode.UNDERLINE: self._underline_action,
            AnnotationMode.STRIKEOUT: self._strikeout_action,
            AnnotationMode.RECT: self._rect_action,
            AnnotationMode.CIRCLE: self._circle_action,
            AnnotationMode.ARROW: self._arrow_action,
            AnnotationMode.FREEHAND: self._freehand_action,
        }
        if mode in action_map:
            action_map[mode].setChecked(True)
        self.mode_changed.emit(mode)

    def _pick_color(self):
        color = QColorDialog.getColor(QColor(self._current_color), self, "注釈の色")
        if color.isValid():
            self._current_color = color.name()
            self._update_color_btn()
            self.color_changed.emit(self._current_color)

    def _update_color_btn(self):
        self._color_btn.setStyleSheet(
            f"background-color: {self._current_color}; border: 1px solid black;"
        )
