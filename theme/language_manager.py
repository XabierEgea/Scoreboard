"""Texts of the application in every available language."""

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

TRANSLATIONS_DIR = Path(__file__).parent.parent / "translations"


class LanguageManager:
    """Loads the translations and returns texts in the current language."""

    def __init__(self, default_language: str = "es") -> None:
        """Load every language file.

        Args:
            default_language: Code of the initial language, such as "es".
        """
        self.current_language = default_language
        self.translations: dict[str, dict[str, Any]] = {}
        self._load_languages()

    def _load_languages(self) -> None:
        """Load the translations folder, skipping the files that are not valid."""
        for file in sorted(TRANSLATIONS_DIR.glob("*.json")):
            try:
                texts = json.loads(file.read_text(encoding="utf-8"))
                if not isinstance(texts, dict):
                    raise ValueError("The translations are not a JSON object")
            except (OSError, ValueError):
                logger.exception("Could not load the language file %s", file)
            else:
                self.translations[file.stem] = texts

    def get(self, key: str, default: str = "") -> str:
        """Return a text in the current language.

        Args:
            key: Path to the text with dots, such as "scoreboard.local".
            default: Returned if the text does not exist.
        """
        value: Any = self.translations.get(self.current_language, {})
        for part in key.split("."):
            if not isinstance(value, dict):
                return default
            value = value.get(part)
        return value if isinstance(value, str) and value else default

    def set_language(self, language_code: str) -> bool:
        """Change the current language.

        Args:
            language_code: Code of the new language, such as "en".

        Returns:
            False if the language does not exist; nothing changes then.
        """
        if language_code not in self.translations:
            return False
        self.current_language = language_code
        return True

    def get_available_languages(self) -> dict[str, str]:
        """Return the name of each language, by its code."""
        return {
            code: texts.get("language_name", code.upper())
            for code, texts in self.translations.items()
        }


# Shared by the whole application
language_manager = LanguageManager(default_language="es")
