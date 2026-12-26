"""User preferences, kept between sessions outside the project folder."""

import logging

from PySide6.QtCore import QSettings

from theme.language_manager import language_manager
from theme.theme import MODES, STYLES

logger = logging.getLogger(__name__)

DEFAULTS = {"mode": "dark", "style": "modern", "language": "es"}


class Preferences:
    """Reads and writes the preferences in the user's configuration folder."""

    def __init__(self) -> None:
        """Open the preferences file, which Qt creates on the first change."""
        self._settings = QSettings(
            QSettings.Format.IniFormat,
            QSettings.Scope.UserScope,
            "Scoreboard",
            "Scoreboard",
        )
        self._options = {
            "mode": MODES,
            "style": STYLES,
            "language": tuple(language_manager.get_available_languages()),
        }

    def get(self, name: str) -> str:
        """Return a preference, or its default if the saved value is not valid.

        Args:
            name: "mode", "style" or "language".
        """
        value = self._settings.value(name)
        return value if value in self._options[name] else DEFAULTS[name]

    def set(self, name: str, value: str) -> None:
        """Save a preference.

        Args:
            name: "mode", "style" or "language".
            value: One of the options of that preference.
        """
        self._settings.setValue(name, value)
        # setValue() never fails: errors are only known after writing.
        self._settings.sync()
        if self._settings.status() != QSettings.Status.NoError:
            logger.warning(
                "Could not save the preference %s in %s: %s",
                name,
                self._settings.fileName(),
                self._settings.status().name,
            )
