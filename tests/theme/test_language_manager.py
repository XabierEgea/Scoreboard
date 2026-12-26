"""Tests for the translations."""

import json
from pathlib import Path
from typing import Any

from theme.language_manager import LanguageManager

TRANSLATIONS = Path(__file__).parents[2] / "translations"


def flatten(texts: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Turn nested translations into {"menu.dark": "Dark", ...}."""
    flat: dict[str, Any] = {}
    for key, value in texts.items():
        if isinstance(value, dict):
            flat |= flatten(value, f"{prefix}{key}.")
        else:
            flat[prefix + key] = value
    return flat


def test_every_language_has_the_same_complete_texts() -> None:
    languages = {
        file.stem: flatten(json.loads(file.read_text(encoding="utf-8")))
        for file in TRANSLATIONS.glob("*.json")
    }

    assert {"es", "en"} <= languages.keys()
    for texts in languages.values():
        assert texts.keys() == languages["en"].keys()
        assert all(isinstance(text, str) and text.strip() for text in texts.values())


def test_missing_key_returns_the_default_text() -> None:
    manager = LanguageManager("es")

    assert manager.get("menu.missing", "Fallback") == "Fallback"
    assert manager.get("menu.dark.missing", "Fallback") == "Fallback"


def test_unknown_language_changes_nothing() -> None:
    manager = LanguageManager("es")

    assert manager.set_language("xx") is False
    assert manager.current_language == "es"
    assert manager.get("menu.dark") == "Oscuro"


def test_languages_are_listed_by_their_own_name() -> None:
    languages = LanguageManager().get_available_languages()

    assert languages["es"] == "Español"
    assert languages["en"] == "English"
