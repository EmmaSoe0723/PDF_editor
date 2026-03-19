import sys

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from src.ui.main_window import MainWindow
from src.utils.config import AppConfig
from src.utils.theme import apply_theme


def run():
    """アプリケーションを起動する"""
    app = QApplication(sys.argv)
    app.setApplicationName("PDF Editor")
    app.setOrganizationName("PythonPDFEditor")

    app.setStyle("Fusion")

    config = AppConfig()
    theme = config.get("theme", "light")
    apply_theme(theme)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())
