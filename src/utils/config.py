import json
import os
from pathlib import Path


class AppConfig:
    """アプリケーション設定の管理クラス"""

    CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "PythonPDFEditor"
    CONFIG_FILE = CONFIG_DIR / "config.json"
    MAX_RECENT_FILES = 10

    DEFAULT_CONFIG = {
        "recent_files": [],
        "last_open_dir": "",
        "last_save_dir": "",
        "theme": "light",
        "language": "ja",
        "window_geometry": None,
        "window_state": None,
        "zoom_level": 1.0,
    }

    def __init__(self):
        self._config = dict(self.DEFAULT_CONFIG)
        self._ensure_config_dir()
        self.load()

    def _ensure_config_dir(self):
        self.CONFIG_DIR.mkdir(parents=True, exist_ok=True)

    def load(self):
        if self.CONFIG_FILE.exists():
            try:
                with open(self.CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                self._config.update(saved)
            except (json.JSONDecodeError, OSError):
                pass

    def save(self):
        try:
            with open(self.CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self._config, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def get(self, key: str, default=None):
        return self._config.get(key, default)

    def set(self, key: str, value):
        self._config[key] = value

    def add_recent_file(self, file_path: str):
        recent = self._config["recent_files"]
        file_path = os.path.normpath(file_path)
        if file_path in recent:
            recent.remove(file_path)
        recent.insert(0, file_path)
        self._config["recent_files"] = recent[: self.MAX_RECENT_FILES]
        self.save()

    def get_recent_files(self) -> list[str]:
        return list(self._config.get("recent_files", []))

    def clear_recent_files(self):
        self._config["recent_files"] = []
        self.save()
