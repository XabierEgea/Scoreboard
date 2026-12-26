"""Tests for the main window."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest
from pytestqt.qtbot import QtBot

from match import Team
from scoreboard import GUIScoreBoard
from theme.language_manager import language_manager


@pytest.fixture
def window(qtbot: QtBot, tmp_path: Path) -> GUIScoreBoard:
    window = GUIScoreBoard(tmp_path)
    qtbot.addWidget(window)
    return window


def saved_sets(folder: Path) -> tuple[list[int], list[int]]:
    state = json.loads((folder / "scoreboard_state.json").read_text(encoding="utf-8"))
    return state["local"]["sets"], state["visitor"]["sets"]


def shown_values(window: GUIScoreBoard) -> tuple[str, str, str]:
    """Return the local points, visitor points and set number on screen."""
    return (
        window.ui.local_points_label.text(),
        window.ui.visitor_points_label.text(),
        window.ui.set_number_label.text(),
    )


def test_buttons_update_the_screen_and_the_file(
    window: GUIScoreBoard, tmp_path: Path
) -> None:
    window.ui.add_local.click()
    window.ui.add_local.click()
    window.ui.subtract_local.click()
    window.ui.next_set.click()
    window.ui.add_visitor.click()
    window.ui.add_visitor.click()
    window.ui.subtrac_visitor.click()

    assert shown_values(window) == ("0", "1", "2")
    assert saved_sets(tmp_path) == ([1, 0, 0], [0, 1, 0])

    window.ui.previous_set.click()
    assert shown_values(window) == ("1", "0", "1")

    window.ui.reset.click()
    assert shown_values(window) == ("0", "0", "1")
    assert saved_sets(tmp_path) == ([0, 0, 0], [0, 0, 0])


def test_next_set_stops_at_the_last_one_and_keeps_saving(
    window: GUIScoreBoard, tmp_path: Path
) -> None:
    for _ in range(4):
        window.ui.next_set.click()
    window.ui.add_local.click()

    assert shown_values(window) == ("1", "0", "3")
    assert saved_sets(tmp_path) == ([0, 0, 1], [0, 0, 0])


def test_changes_from_another_control_reach_the_screen_and_the_file(
    window: GUIScoreBoard, tmp_path: Path
) -> None:
    """A future remote control will use the match directly."""
    window.match.next_set()
    window.match.add_point(Team.VISITOR)

    assert shown_values(window) == ("0", "1", "2")
    assert saved_sets(tmp_path) == ([0, 0, 0], [0, 1, 0])


def test_warns_in_the_status_bar_when_saving_fails(window: GUIScoreBoard) -> None:
    assert window.save_warning.text() == ""

    with patch("filewriter.json.dump", side_effect=OSError("disk full")):
        window.ui.add_local.click()

    assert window.ui.local_points_label.text() == "1"
    assert window.save_warning.text() == language_manager.get("scoreboard.save_error")
    assert window.save_warning.text() != ""
    assert window.save_warning.parent() is window.ui.statusbar


def test_second_reset_retries_a_failed_save(
    window: GUIScoreBoard, tmp_path: Path
) -> None:
    window.ui.add_local.click()
    with patch("filewriter.json.dump", side_effect=OSError("disk full")):
        window.ui.reset.click()

    window.ui.reset.click()

    assert saved_sets(tmp_path) == ([0, 0, 0], [0, 0, 0])
    assert window.save_warning.text() == ""


def test_warning_disappears_after_a_successful_save(window: GUIScoreBoard) -> None:
    with patch("filewriter.json.dump", side_effect=OSError("disk full")):
        window.ui.add_local.click()

    window.ui.add_local.click()

    assert window.save_warning.text() == ""
