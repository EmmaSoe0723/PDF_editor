"""テーマ管理 — ライト/ダークモード切り替え"""

from PySide6.QtWidgets import QApplication

LIGHT_STYLE = ""

DARK_STYLE = """
QMainWindow, QDialog {
    background-color: #2b2b2b;
    color: #e0e0e0;
}
QMenuBar {
    background-color: #333333;
    color: #e0e0e0;
}
QMenuBar::item:selected {
    background-color: #505050;
}
QMenu {
    background-color: #3c3c3c;
    color: #e0e0e0;
    border: 1px solid #555555;
}
QMenu::item:selected {
    background-color: #505050;
}
QToolBar {
    background-color: #333333;
    border: none;
    spacing: 3px;
    padding: 2px;
}
QToolBar QToolButton {
    color: #e0e0e0;
    background-color: transparent;
    border: 1px solid transparent;
    padding: 3px;
    border-radius: 3px;
}
QToolBar QToolButton:hover {
    background-color: #505050;
    border: 1px solid #666666;
}
QToolBar QToolButton:checked {
    background-color: #4a6a8a;
    border: 1px solid #5a7a9a;
}
QStatusBar {
    background-color: #333333;
    color: #e0e0e0;
}
QSplitter::handle {
    background-color: #444444;
}
QListWidget, QListView, QTreeWidget, QTreeView, QTableWidget, QTableView {
    background-color: #2b2b2b;
    color: #e0e0e0;
    border: 1px solid #555555;
    alternate-background-color: #333333;
}
QListWidget::item:selected, QListView::item:selected {
    background-color: #4a6a8a;
}
QListWidget::item:hover {
    background-color: #3a3a3a;
}
QTextEdit, QPlainTextEdit, QLineEdit {
    background-color: #1e1e1e;
    color: #e0e0e0;
    border: 1px solid #555555;
    selection-background-color: #4a6a8a;
}
QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #1e1e1e;
    color: #e0e0e0;
    border: 1px solid #555555;
    padding: 2px;
}
QComboBox::drop-down {
    border: none;
    background-color: #444444;
}
QComboBox QAbstractItemView {
    background-color: #2b2b2b;
    color: #e0e0e0;
    selection-background-color: #4a6a8a;
}
QPushButton {
    background-color: #444444;
    color: #e0e0e0;
    border: 1px solid #555555;
    padding: 5px 15px;
    border-radius: 3px;
}
QPushButton:hover {
    background-color: #505050;
}
QPushButton:pressed {
    background-color: #3a3a3a;
}
QPushButton:default {
    border: 1px solid #6a8aaa;
}
QGroupBox {
    color: #e0e0e0;
    border: 1px solid #555555;
    border-radius: 4px;
    margin-top: 8px;
    padding-top: 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 5px;
}
QTabWidget::pane {
    border: 1px solid #555555;
    background-color: #2b2b2b;
}
QTabBar::tab {
    background-color: #333333;
    color: #e0e0e0;
    padding: 6px 16px;
    border: 1px solid #555555;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected {
    background-color: #2b2b2b;
}
QTabBar::tab:hover {
    background-color: #444444;
}
QCheckBox, QRadioButton {
    color: #e0e0e0;
}
QLabel {
    color: #e0e0e0;
}
QSlider::groove:horizontal {
    background: #555555;
    height: 4px;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #888888;
    width: 14px;
    margin: -5px 0;
    border-radius: 7px;
}
QProgressBar {
    background-color: #333333;
    color: #e0e0e0;
    border: 1px solid #555555;
    border-radius: 3px;
    text-align: center;
}
QProgressBar::chunk {
    background-color: #4a6a8a;
    border-radius: 2px;
}
QScrollBar:vertical {
    background-color: #2b2b2b;
    width: 12px;
}
QScrollBar::handle:vertical {
    background-color: #555555;
    min-height: 20px;
    border-radius: 4px;
    margin: 2px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QScrollBar:horizontal {
    background-color: #2b2b2b;
    height: 12px;
}
QScrollBar::handle:horizontal {
    background-color: #555555;
    min-width: 20px;
    border-radius: 4px;
    margin: 2px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
QGraphicsView {
    background-color: #1a1a1a;
    border: none;
}
"""


def apply_theme(theme: str):
    """テーマを適用する (light / dark)"""
    app = QApplication.instance()
    if app is None:
        return
    if theme == "dark":
        app.setStyleSheet(DARK_STYLE)
    else:
        app.setStyleSheet(LIGHT_STYLE)
