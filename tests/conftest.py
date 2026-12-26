"""Shared pytest configuration."""

import os
from pathlib import Path

import pytest

# Run Qt without a display. Must be set before the QApplication is created.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QSettings  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_preferences(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Keep the tests away from the real preferences of the user."""
    folder = tmp_path_factory.mktemp("preferences")
    QSettings.setPath(
        QSettings.Format.IniFormat, QSettings.Scope.UserScope, str(folder)
    )
    return folder
