"""Tests for the main window."""

from pathlib import Path
from unittest.mock import patch

import pytest
from pytestqt.qtbot import QtBot

from scoreboard import GUIScoreBoard
from theme.language_manager import language_manager


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> GUIScoreBoard:
    window = GUIScoreBoard(tmp_path)
    qtbot.addWidget(window)
    return window


def test_warns_in_the_status_bar_when_saving_fails(window: GUIScoreBoard) -> None:
    assert window.save_warning.text() == ""

    with patch("filewriter.json.dump", side_effect=OSError("disk full")):
        window.ui.add_local.click()

    assert window.ui.local_points_label.text() == "1"
    assert window.save_warning.text() == language_manager.get("scoreboard.save_error")
    assert window.save_warning.text() != ""
    assert window.save_warning.parent() is window.ui.statusbar


def test_warning_disappears_after_a_successful_save(window: GUIScoreBoard) -> None:
    with patch("filewriter.json.dump", side_effect=OSError("disk full")):
        window.ui.add_local.click()

    window.ui.add_local.click()

    assert window.save_warning.text() == ""
