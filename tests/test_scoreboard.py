"""Tests for the main window."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QMessageBox, QPushButton
from pytestqt.qtbot import QtBot

from match import Team
from preferences import Preferences
from scoreboard import GUIScoreBoard
from secondary_windows.color_picker_dialog import ColorPickerDialog
from theme.colors_light import LightColors
from theme.language_manager import language_manager

SAVED_STATE: dict[str, Any] = {
    "local": {"name": "Team 1", "color": "#112233", "sets": [15, 4, 0]},
    "visitor": {"name": "Peña Ágora", "color": "#445566", "sets": [9, 7, 0]},
    "style": "tv",
    "current_set": 2,
}


@pytest.fixture
def open_window(qtbot: QtBot, tmp_path: Path) -> Callable[[], GUIScoreBoard]:
    """Open a window on the same folder, as when the app is started again."""

    def _open() -> GUIScoreBoard:
        window = GUIScoreBoard(tmp_path)
        qtbot.addWidget(window)
        return window

    return _open


@pytest.fixture
def window(open_window: Callable[[], GUIScoreBoard]) -> GUIScoreBoard:
    return open_window()


@pytest.fixture
def restored_window(
    open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> GUIScoreBoard:
    """A window opened with SAVED_STATE already on disk."""
    write_state(tmp_path, SAVED_STATE)
    return open_window()


def write_state(folder: Path, state: dict[str, Any]) -> None:
    (folder / "scoreboard_state.json").write_text(json.dumps(state), encoding="utf-8")


def read_state(folder: Path) -> dict[str, Any]:
    return json.loads((folder / "scoreboard_state.json").read_text(encoding="utf-8"))


def shown_names(window: GUIScoreBoard) -> tuple[str, str]:
    return (
        window.ui.local_team_name_input.text(),
        window.ui.visitor_team_name_input.text(),
    )


def background(button: QPushButton) -> str:
    """Return the normal background color set in a button's stylesheet."""
    return button.styleSheet().split("background-color:")[1].split(";")[0].strip()


def answer_dialog(role: QMessageBox.ButtonRole) -> None:
    """Press the button with that role in the next message box."""

    def press() -> None:
        box = QApplication.activeModalWidget()
        assert isinstance(box, QMessageBox)
        next(b for b in box.buttons() if box.buttonRole(b) == role).click()

    QTimer.singleShot(0, press)


def pick_color(dialog: ColorPickerDialog, color: str) -> None:
    """Choose a color for the local team without opening the system dialog."""
    with patch(
        "secondary_windows.color_picker_dialog.QColorDialog.getColor",
        return_value=QColor(color),
    ):
        dialog.ui.local_color_button.click()


def saved_sets(folder: Path) -> tuple[list[int], list[int]]:
    state = read_state(folder)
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
    window.ui.subtract_visitor.click()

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


# Restoring the match


def test_reopening_restores_the_match(
    restored_window: GUIScoreBoard, tmp_path: Path
) -> None:
    ui = restored_window.ui

    assert shown_values(restored_window) == ("4", "7", "2")
    assert shown_names(restored_window) == ("Team 1", "Peña Ágora")
    assert background(ui.add_local) == "#112233"
    assert background(ui.add_visitor) == "#445566"
    assert read_state(tmp_path) == SAVED_STATE


def test_match_continues_after_closing_the_app(
    window: GUIScoreBoard, open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    window.ui.add_local.click()
    window.ui.next_set.click()
    window.ui.local_team_name_input.setText("Iruña")
    window.close()

    reopened = open_window()
    reopened.ui.add_visitor.click()

    assert shown_values(reopened) == ("0", "1", "2")
    assert shown_names(reopened) == ("Iruña", "")
    assert saved_sets(tmp_path) == ([1, 0, 0], [0, 1, 0])


def test_starts_from_zero_without_a_file(window: GUIScoreBoard) -> None:
    assert shown_values(window) == ("0", "0", "1")
    assert shown_names(window) == ("", "")


def test_damaged_file_is_kept_as_a_backup_with_a_warning(
    open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    damaged = json.dumps(SAVED_STATE) + ","
    (tmp_path / "scoreboard_state.json").write_text(damaged, encoding="utf-8")

    window = open_window()

    backup = tmp_path / "scoreboard_state.json.bak"
    assert backup.read_text(encoding="utf-8") == damaged
    assert backup.name in window.load_warning.text()
    assert shown_values(window) == ("0", "0", "1")


def test_file_that_fails_to_be_read_is_kept_as_a_backup_with_a_warning(
    open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    write_state(tmp_path, SAVED_STATE)

    real_read_text = Path.read_text

    def fail_for_the_state(path: Path, *args: Any, **kwargs: Any) -> str:
        if path.name == "scoreboard_state.json":
            raise PermissionError(13, "In use")
        return real_read_text(path, *args, **kwargs)

    with patch.object(Path, "read_text", fail_for_the_state):
        window = open_window()

    backup = tmp_path / "scoreboard_state.json.bak"
    assert json.loads(backup.read_text(encoding="utf-8")) == SAVED_STATE
    assert backup.name in window.load_warning.text()


def test_does_not_mention_a_backup_that_could_not_be_made(
    open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    (tmp_path / "scoreboard_state.json").write_text("{", encoding="utf-8")

    with (
        patch("os.replace", side_effect=PermissionError(13, "In use")),
        patch("time.sleep"),
    ):
        window = open_window()

    assert window.load_warning.text() == language_manager.get("scoreboard.load_error")
    assert (tmp_path / "scoreboard_state.json").read_text(encoding="utf-8") == "{"


@pytest.mark.parametrize("state", [None, SAVED_STATE])
def test_no_backup_or_warning_when_the_file_is_missing_or_valid(
    open_window: Callable[[], GUIScoreBoard],
    tmp_path: Path,
    state: dict[str, Any] | None,
) -> None:
    if state:
        write_state(tmp_path, state)

    window = open_window()

    assert window.load_warning.text() == ""
    assert not (tmp_path / "scoreboard_state.json.bak").exists()


def test_load_warning_stays_until_a_new_match(
    open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    (tmp_path / "scoreboard_state.json").write_text("{", encoding="utf-8")
    window = open_window()

    window.ui.add_local.click()
    window.ui.next_set.click()
    assert window.load_warning.text() != ""

    answer_dialog(QMessageBox.ButtonRole.AcceptRole)
    window.ui.actionNewMatch.trigger()
    assert window.load_warning.text() == ""


def test_reset_keeps_names_and_colors(
    restored_window: GUIScoreBoard, tmp_path: Path
) -> None:
    restored_window.ui.reset.click()

    state = read_state(tmp_path)
    assert state["local"] == {**SAVED_STATE["local"], "sets": [0, 0, 0]}
    assert state["visitor"] == {**SAVED_STATE["visitor"], "sets": [0, 0, 0]}
    assert state["current_set"] == 1
    assert shown_names(restored_window) == ("Team 1", "Peña Ágora")


def test_new_match_clears_everything_when_confirmed(
    restored_window: GUIScoreBoard, tmp_path: Path
) -> None:
    answer_dialog(QMessageBox.ButtonRole.AcceptRole)
    restored_window.ui.actionNewMatch.trigger()

    assert shown_values(restored_window) == ("0", "0", "1")
    assert shown_names(restored_window) == ("", "")
    assert background(restored_window.ui.add_local) == "#E53935"
    assert read_state(tmp_path) == {
        "local": {"name": "LOCAL", "color": "#E53935", "sets": [0, 0, 0]},
        "visitor": {"name": "VISITOR", "color": "#1E88E5", "sets": [0, 0, 0]},
        "style": "tv",
        "current_set": 1,
    }


def test_new_match_changes_nothing_when_cancelled(
    restored_window: GUIScoreBoard, tmp_path: Path
) -> None:
    answer_dialog(QMessageBox.ButtonRole.RejectRole)
    restored_window.ui.actionNewMatch.trigger()

    assert shown_values(restored_window) == ("4", "7", "2")
    assert shown_names(restored_window) == ("Team 1", "Peña Ágora")
    assert read_state(tmp_path) == SAVED_STATE


# Colors


def test_cancelling_the_color_picker_keeps_the_colors(
    restored_window: GUIScoreBoard, tmp_path: Path
) -> None:
    def pick_and_cancel(dialog: ColorPickerDialog) -> int:
        pick_color(dialog, "#abcdef")
        dialog.ui.cancel_button.click()
        return dialog.result()

    with patch.object(ColorPickerDialog, "exec", pick_and_cancel):
        restored_window.ui.actionColors.trigger()

    assert background(restored_window.ui.add_local) == "#112233"
    assert read_state(tmp_path) == SAVED_STATE
    assert ColorPickerDialog(restored_window).get_colors()["local"] == "#112233"


def test_applying_the_color_picker_changes_buttons_and_file(
    restored_window: GUIScoreBoard, tmp_path: Path
) -> None:
    def pick_and_apply(dialog: ColorPickerDialog) -> int:
        pick_color(dialog, "#abcdef")
        dialog.ui.apply_button.click()
        return dialog.result()

    with patch.object(ColorPickerDialog, "exec", pick_and_apply):
        restored_window.ui.actionColors.trigger()

    assert background(restored_window.ui.add_local) == "#abcdef"
    assert background(restored_window.ui.add_visitor) == "#445566"
    assert read_state(tmp_path)["local"]["color"] == "#abcdef"


def test_both_set_buttons_have_the_same_color(window: GUIScoreBoard) -> None:
    assert window.ui.previous_set.styleSheet() == window.ui.next_set.styleSheet()


# Theme, language and preferences


def test_every_theme_is_accepted_by_qt(window: GUIScoreBoard, qtlog: Any) -> None:
    window.show()
    ui = window.ui
    for mode in (ui.actionLight, ui.actionDark):
        for style in (ui.actionClassic, ui.actionModern):
            mode.trigger()
            style.trigger()

    assert [r.message for r in qtlog.records if "stylesheet" in r.message] == []


def test_opening_the_window_applies_the_saved_theme(
    open_window: Callable[[], GUIScoreBoard], qapp: QApplication
) -> None:
    open_window().ui.actionLight.trigger()
    open_window().ui.actionClassic.trigger()
    style_sheet = qapp.styleSheet()
    background_color = qapp.palette().color(QPalette.ColorRole.Window).name()

    qapp.setStyleSheet("")
    window = open_window()

    assert qapp.styleSheet() == style_sheet
    assert qapp.palette().color(QPalette.ColorRole.Window).name() == background_color
    assert background_color == LightColors.BACKGROUND.lower()
    assert window.ui.actionLight.isChecked()
    assert window.ui.actionClassic.isChecked()


def test_choosing_a_language_translates_the_window(
    restored_window: GUIScoreBoard,
) -> None:
    ui = restored_window.ui
    assert ui.reset.text() == "REINICIAR"

    ui.language_actions["en"].trigger()

    assert ui.reset.text() == "RESET"
    assert ui.menuOptions.title() == "Options"
    assert ui.menuLanguage.title() == "Language"
    assert shown_values(restored_window) == ("4", "7", "2")
    assert shown_names(restored_window) == ("Team 1", "Peña Ágora")


def test_warnings_follow_the_language(
    open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    (tmp_path / "scoreboard_state.json").write_text("{", encoding="utf-8")
    window = open_window()
    with patch("filewriter.json.dump", side_effect=OSError("disk full")):
        window.ui.add_local.click()

    window.ui.language_actions["en"].trigger()

    assert window.save_warning.text().startswith("Could not save")
    assert window.load_warning.text().startswith("Could not read")


def test_language_does_not_bring_back_old_warnings(window: GUIScoreBoard) -> None:
    window.ui.language_actions["en"].trigger()

    assert window.save_warning.text() == ""
    assert window.load_warning.text() == ""


def test_reopening_keeps_the_language(
    open_window: Callable[[], GUIScoreBoard],
) -> None:
    open_window().ui.language_actions["en"].trigger()

    assert open_window().ui.reset.text() == "RESET"


def test_menu_marks_only_the_active_options(window: GUIScoreBoard) -> None:
    ui = window.ui
    assert (ui.actionDark.isChecked(), ui.actionLight.isChecked()) == (True, False)
    assert (ui.actionModern.isChecked(), ui.actionClassic.isChecked()) == (True, False)

    ui.actionLight.trigger()
    ui.actionClassic.trigger()
    ui.language_actions["en"].trigger()

    assert (ui.actionDark.isChecked(), ui.actionLight.isChecked()) == (False, True)
    assert (ui.actionModern.isChecked(), ui.actionClassic.isChecked()) == (False, True)
    assert ui.language_actions["en"].isChecked()
    assert not ui.language_actions["es"].isChecked()
    assert Preferences().get("language") == "en"


# Appearance


def score_labels(window: GUIScoreBoard) -> list[QLabel]:
    ui = window.ui
    return [ui.local_points_label, ui.set_number_label, ui.visitor_points_label]


def center_x(window: GUIScoreBoard, label: QLabel) -> int:
    return label.mapTo(window, QPoint(label.width() // 2, 0)).x()


def test_scores_are_large_and_cannot_be_edited(window: GUIScoreBoard) -> None:
    for label in score_labels(window):
        assert isinstance(label, QLabel)
        assert not label.textInteractionFlags() & Qt.TextInteractionFlag.TextEditable
        assert label.font().pointSize() >= 3 * window.ui.add_local.font().pointSize()


@pytest.mark.parametrize("language", ["es", "en"])
@pytest.mark.parametrize("style", ["modern", "classic"])
def test_no_button_cuts_its_text(
    open_window: Callable[[], GUIScoreBoard], language: str, style: str
) -> None:
    Preferences().set("language", language)
    Preferences().set("style", style)
    window = open_window()
    window.show()
    window.resize(window.minimumSizeHint())
    QApplication.processEvents()

    for button in window.findChildren(QPushButton):
        assert button.width() >= button.sizeHint().width(), button.text()
        assert button.height() >= button.sizeHint().height(), button.text()


def test_button_text_adapts_to_the_team_color(restored_window: GUIScoreBoard) -> None:
    button = restored_window.ui.add_local
    assert "color: #FFFFFF" in button.styleSheet()

    def pick_and_apply(dialog: ColorPickerDialog) -> int:
        pick_color(dialog, "#ffff00")
        dialog.ui.apply_button.click()
        return dialog.result()

    with patch.object(ColorPickerDialog, "exec", pick_and_apply):
        restored_window.ui.actionColors.trigger()

    assert "color: #000000" in button.styleSheet()


def test_scores_stay_centered_when_the_window_grows(window: GUIScoreBoard) -> None:
    ui = window.ui
    titles = [ui.local_label, ui.set_label, ui.visitor_label]
    window.show()

    for width, height in ((900, 520), (1600, 900)):
        window.resize(width, height)
        QApplication.processEvents()

        assert (window.width(), window.height()) == (width, height)
        for title, score in zip(titles, score_labels(window), strict=True):
            assert score.alignment() == Qt.AlignmentFlag.AlignCenter
            assert abs(center_x(window, score) - center_x(window, title)) <= 1
        # All three are at the same height.
        assert (
            len({s.mapTo(window, QPoint(0, 0)).y() for s in score_labels(window)}) == 1
        )


def test_nothing_is_cut_with_larger_system_text(window: GUIScoreBoard) -> None:
    widgets = [
        *window.findChildren(QPushButton),
        window.ui.local_team_name_input,
        window.ui.visitor_team_name_input,
    ]
    for widget in widgets:
        font = widget.font()
        font.setPointSizeF(font.pointSizeF() * 1.5)
        widget.setFont(font)
    window.show()
    window.resize(window.minimumSizeHint())
    QApplication.processEvents()

    for widget in widgets:
        assert widget.height() >= widget.sizeHint().height()
        assert widget.width() >= widget.minimumSizeHint().width()


def test_typing_does_not_change_a_name_when_the_window_opens(
    window: GUIScoreBoard,
) -> None:
    window.show()
    window.activateWindow()
    QApplication.processEvents()

    assert not isinstance(QApplication.focusWidget(), QLineEdit)
    assert window.ui.local_team_name_input.placeholderText() != ""


@pytest.mark.parametrize("style", ["modern", "classic"])
def test_keyboard_focus_is_visible_on_buttons(
    open_window: Callable[[], GUIScoreBoard], style: str
) -> None:
    Preferences().set("style", style)
    window = open_window()
    window.show()
    window.activateWindow()
    QApplication.processEvents()
    button = window.ui.reset
    button.clearFocus()
    without_focus = button.grab().toImage()

    button.setFocus(Qt.FocusReason.TabFocusReason)
    QApplication.processEvents()

    assert button.hasFocus()
    assert button.grab().toImage() != without_focus


def test_clicking_a_button_does_not_leave_it_selected(
    window: GUIScoreBoard, qtbot: QtBot
) -> None:
    """The space bar must not repeat the last button that was clicked."""
    window.show()
    window.activateWindow()
    QApplication.processEvents()
    qtbot.mouseClick(window.ui.add_local, Qt.MouseButton.LeftButton)

    assert not window.ui.add_local.hasFocus()


@pytest.mark.parametrize("style", ["modern", "classic"])
def test_keyboard_focus_is_visible_in_the_color_picker(
    open_window: Callable[[], GUIScoreBoard], qtbot: QtBot, style: str
) -> None:
    Preferences().set("style", style)
    dialog = ColorPickerDialog(open_window())
    qtbot.addWidget(dialog)
    dialog.show()
    dialog.activateWindow()
    dialog.ui.cancel_button.setFocus()
    QApplication.processEvents()
    button = dialog.ui.local_color_button
    without_focus = button.grab().toImage()

    button.setFocus(Qt.FocusReason.TabFocusReason)
    QApplication.processEvents()

    assert button.grab().toImage() != without_focus


# Overlay designs


@pytest.fixture
def designs(tmp_path: Path) -> None:
    """Three designs in the overlay folder: two known and one from the user."""
    (tmp_path / "styles").mkdir()
    for name in ("classic", "tv", "my-club"):
        (tmp_path / "styles" / f"{name}.css").touch()


def checked_designs(window: GUIScoreBoard) -> list[str]:
    actions = window.ui.design_actions.items()
    return [name for name, action in actions if action.isChecked()]


@pytest.mark.usefixtures("designs")
def test_menu_lists_the_designs_and_marks_the_active_one(
    restored_window: GUIScoreBoard,
) -> None:
    assert set(restored_window.ui.design_actions) == {"classic", "tv", "my-club"}
    assert checked_designs(restored_window) == ["tv"]


@pytest.mark.usefixtures("designs")
def test_unknown_design_marks_the_one_that_the_overlay_shows(
    open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    write_state(tmp_path, {**SAVED_STATE, "style": "modern"})

    assert checked_designs(open_window()) == ["classic"]


@pytest.mark.usefixtures("designs")
def test_chosen_design_is_saved_and_kept(
    window: GUIScoreBoard, open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    window.ui.design_actions["my-club"].trigger()
    assert read_state(tmp_path)["style"] == "my-club"

    answer_dialog(QMessageBox.ButtonRole.AcceptRole)
    window.ui.actionNewMatch.trigger()
    assert read_state(tmp_path)["style"] == "my-club"
    assert checked_designs(window) == ["my-club"]

    assert checked_designs(open_window()) == ["my-club"]


@pytest.mark.usefixtures("designs")
def test_design_names_are_translated(window: GUIScoreBoard) -> None:
    actions = window.ui.design_actions
    assert window.ui.menuDesign.title() == "Diseño del overlay"
    assert actions["tv"].text() == "Televisión"
    assert actions["my-club"].text() == "My club"

    window.ui.language_actions["en"].trigger()

    assert window.ui.menuDesign.title() == "Overlay design"
    assert actions["tv"].text() == "Television"
    assert actions["my-club"].text() == "My club"


def test_design_of_the_user_keeps_its_capital_letters(
    open_window: Callable[[], GUIScoreBoard], tmp_path: Path
) -> None:
    (tmp_path / "styles").mkdir()
    (tmp_path / "styles" / "club-ABC.css").touch()

    assert open_window().ui.design_actions["club-ABC"].text() == "Club ABC"


def test_design_with_a_wrong_name_is_skipped_with_a_warning(
    open_window: Callable[[], GUIScoreBoard],
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    (tmp_path / "styles").mkdir()
    for name in ("classic", "peña"):
        (tmp_path / "styles" / f"{name}.css").touch()

    window = open_window()

    assert set(window.ui.design_actions) == {"classic"}
    warnings = [r.getMessage() for r in caplog.records if r.levelname == "WARNING"]
    assert len(warnings) == 1
    assert "peña.css" in warnings[0]
