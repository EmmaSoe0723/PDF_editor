"""簡易国際化（i18n）— JSON翻訳ファイルベース"""

import json
import os
from pathlib import Path

_I18N_DIR = Path(__file__).parent.parent / "resources" / "i18n"
_current_lang = "ja"
_translations: dict[str, str] = {}


def set_language(lang: str):
    """言語を設定し、翻訳ファイルを読み込む"""
    global _current_lang, _translations
    _current_lang = lang
    lang_file = _I18N_DIR / f"{lang}.json"
    if lang_file.exists():
        with open(lang_file, "r", encoding="utf-8") as f:
            _translations = json.load(f)
    else:
        _translations = {}


def t(key: str, default: str = "") -> str:
    """翻訳キーから翻訳文字列を取得する"""
    return _translations.get(key, default or key)


def get_language() -> str:
    """現在の言語を取得する"""
    return _current_lang


def available_languages() -> list[tuple[str, str]]:
    """利用可能な言語の一覧を返す [(code, display_name), ...]"""
    langs = []
    for f in _I18N_DIR.glob("*.json"):
        code = f.stem
        try:
            with open(f, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            name = data.get("language", code)
        except Exception:
            name = code
        langs.append((code, name))
    return sorted(langs)


# 初期読み込み
set_language(_current_lang)
