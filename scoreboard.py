"""Desktop application that controls the scoreboard shown in OBS."""

import logging
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QSignalBlocker
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
)

from filewriter import DEFAULT_STATE, FileWriter
from gui_files.scoreboard_ui import ScoreboardUi
from match import Match, Team
from preferences import Preferences
from secondary_windows.color_picker_dialog import ColorPickerDialog
from theme.dynamic_colors import apply_dynamic_colors
from theme.language_manager import language_manager
from theme.state import ThemeState
from theme.theme import apply_theme

logger = logging.getLogger(__name__)


def find_overlay_folder() -> Path:
    """Return the folder of the overlay, for Python and for the executable."""
    # Set by PyInstaller. build.py copies the overlay next to the executable.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "overlay"
    return Path(__file__).resolve().parent / "overlay"


def _find_designs(folder: Path) -> list[str]:
    """Return the names of the overlay designs: one CSS file for each."""
    designs = []
    for file in sorted(folder.glob("*.css")):
        # The same names that overlay.js accepts.
        if re.fullmatch(r"[a-zA-Z0-9-]+", file.stem):
            designs.append(file.stem)
        else:
            logger.warning(
                "Design %s skipped: use only letters without accents, "
                "digits and hyphens in its name",
                file.name,
            )
    return designs


class GUIScoreBoard(QMainWindow):
    """Main scoreboard window that shows and controls a match."""

    def __init__(self, root_path: Path) -> None:
        """Initialize the scoreboard window with UI setup and event connections.

        Args:
            root_path: Folder of the overlay, with its designs and the state file
        """
        super().__init__()
        self.preferences = Preferences()
        language_manager.set_language(self.preferences.get("language"))
        self.ui = ScoreboardUi(self, designs=_find_designs(root_path / "styles"))
        self.match = Match()
        self._save_failed = False
        self._load_failed = False
        # A permanent widget: menu hints would erase a showMessage() text.
        self.save_warning = QLabel()
        self.ui.statusbar.addPermanentWidget(self.save_warning)
        self.load_warning = QLabel()
        self.ui.statusbar.addPermanentWidget(self.load_warning)
        self.scoreboard = FileWriter(root_path, on_save=self._show_save_result)
        self._load_failed = self.scoreboard.load_failed
        self._show_warnings()

        self.ui.add_local.clicked.connect(lambda: self.match.add_point(Team.LOCAL))
        self.ui.add_visitor.clicked.connect(lambda: self.match.add_point(Team.VISITOR))
        self.ui.subtract_local.clicked.connect(
            lambda: self.match.subtract_point(Team.LOCAL)
        )
        self.ui.subtract_visitor.clicked.connect(
            lambda: self.match.subtract_point(Team.VISITOR)
        )
        self.ui.next_set.clicked.connect(lambda: self.match.next_set())
        self.ui.previous_set.clicked.connect(lambda: self.match.previous_set())
        self.ui.reset.clicked.connect(lambda: self.match.reset())
        self.ui.actionNewMatch.triggered.connect(self.start_new_match)
        self.ui.actionColors.triggered.connect(self.open_color_picker)
        self.ui.local_team_name_input.textChanged.connect(
            lambda name: self.scoreboard.set_name(Team.LOCAL, name)
        )
        self.ui.visitor_team_name_input.textChanged.connect(
            lambda name: self.scoreboard.set_name(Team.VISITOR, name)
        )

        self._apply_theme()
        self._setup_preference_menus()
        self._setup_design_menu()

        self.match.subscribe(self._show_match)
        self.match.subscribe(self._save_match)
        self._restore_match()

    def _apply_theme(self) -> None:
        """Apply the mode and style in the preferences."""
        apply_theme(
            QApplication.instance(),
            mode=self.preferences.get("mode"),
            style=self.preferences.get("style"),
        )

    def _setup_preference_menus(self) -> None:
        """Make each menu change its preference and mark the active option."""
        self._setup_preference_menu(
            "mode",
            {"dark": self.ui.actionDark, "light": self.ui.actionLight},
            self._apply_theme,
        )
        self._setup_preference_menu(
            "style",
            {"modern": self.ui.actionModern, "classic": self.ui.actionClassic},
            self._apply_theme,
        )
        self._setup_preference_menu(
            "language", self.ui.language_actions, self._apply_language
        )

    def _setup_preference_menu(
        self, name: str, actions: dict[str, QAction], apply: Callable[[], None]
    ) -> None:
        """Connect the options of one preference.

        Args:
            name: Name of the preference
            actions: Menu entry of each option
            apply: Called after saving the chosen option
        """

        def choose(value: str) -> None:
            self.preferences.set(name, value)
            apply()

        self._setup_options(actions, self.preferences.get(name), choose)

    def _setup_design_menu(self) -> None:
        """Let the user choose the overlay design, saved with the match."""
        designs = self.ui.design_actions
        saved = self.scoreboard.get_state()["style"]
        # The overlay shows the default design instead of an unknown one.
        active = saved if saved in designs else DEFAULT_STATE["style"]
        self._setup_options(designs, active, self.scoreboard.set_style)

    def _setup_options(
        self, actions: dict[str, QAction], active: str, choose: Callable[[str], None]
    ) -> None:
        """Make menu entries exclusive, with a mark on the active one.

        Args:
            actions: Menu entry of each option
            active: Option to mark
            choose: Called with the option that the user picks
        """
        group = QActionGroup(self)
        for value, action in actions.items():
            action.setCheckable(True)
            action.setChecked(value == active)
            action.setData(value)
            group.addAction(action)
        group.triggered.connect(lambda action: choose(action.data()))

    def _apply_language(self) -> None:
        """Translate the window to the language in the preferences."""
        language_manager.set_language(self.preferences.get("language"))
        self.ui.retranslate()
        self._show_warnings()

    def _show_warnings(self) -> None:
        """Show in the status bar the problems with the state file."""
        save_text = load_text = ""
        if self._save_failed:
            save_text = language_manager.get(
                "scoreboard.save_error", "Could not save: the overlay is not up to date"
            )
        if self._load_failed:
            load_text = language_manager.get(
                "scoreboard.load_error", "Could not read the saved match."
            )
            if self.scoreboard.backup_file:
                backup = language_manager.get("scoreboard.backup", "Backup:")
                load_text = f"{load_text} {backup} {self.scoreboard.backup_file.name}"
        self.save_warning.setText(save_text)
        self.load_warning.setText(load_text)

    def _restore_match(self) -> None:
        """Continue the match in the state file."""
        state = self.scoreboard.get_state()
        self._show_teams()
        self.match.restore(
            current_set=state["current_set"],
            local=state["local"]["sets"],
            visitor=state["visitor"]["sets"],
        )

    def _show_teams(self) -> None:
        """Show the names and colors in the state file."""
        state = self.scoreboard.get_state()
        self._show_name(self.ui.local_team_name_input, Team.LOCAL, state)
        self._show_name(self.ui.visitor_team_name_input, Team.VISITOR, state)
        ThemeState.local_color = state["local"]["color"]
        ThemeState.visitor_color = state["visitor"]["color"]
        apply_dynamic_colors(self.ui)

    def _show_name(
        self, name_input: QLineEdit, team: Team, state: dict[str, Any]
    ) -> None:
        """Show a team name, leaving the input empty for the default one."""
        name = state[team.value]["name"]
        # The name comes from the file: do not save it again.
        with QSignalBlocker(name_input):
            name_input.setText(
                "" if name == DEFAULT_STATE[team.value]["name"] else name
            )

    def start_new_match(self) -> None:
        """Clear points, names and colors, if the user confirms it."""
        if self._confirm_new_match():
            self.scoreboard.reset()
            self._show_teams()
            self.match.reset()
            self._load_failed = False
            self._show_warnings()

    def _confirm_new_match(self) -> bool:
        """Ask before deleting the current match."""
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(language_manager.get("new_match.title", "New match"))
        box.setText(
            language_manager.get(
                "new_match.message",
                "The points, names and colors of the current match will be deleted.",
            )
        )
        accept = box.addButton(
            language_manager.get("new_match.accept", "Start new match"),
            QMessageBox.ButtonRole.AcceptRole,
        )
        cancel = box.addButton(
            language_manager.get("new_match.cancel", "Cancel"),
            QMessageBox.ButtonRole.RejectRole,
        )
        box.setDefaultButton(cancel)
        box.exec()
        return box.clickedButton() == accept

    def _show_save_result(self, saved: bool) -> None:
        """Warn in the status bar while the state cannot be saved.

        Args:
            saved: Whether the last save worked
        """
        self._save_failed = not saved
        self._show_warnings()

    def _show_match(self) -> None:
        """Show the current set and its points."""
        self.ui.local_points_label.setText(str(self.match.score(Team.LOCAL)))
        self.ui.visitor_points_label.setText(str(self.match.score(Team.VISITOR)))
        self.ui.set_number_label.setText(str(self.match.current_set))

    def _save_match(self) -> None:
        """Write the points of every set to the state file."""
        self.scoreboard.set_scores(
            local=self.match.sets(Team.LOCAL),
            visitor=self.match.sets(Team.VISITOR),
            current_set=self.match.current_set,
        )

    def open_color_picker(self) -> None:
        """Let the user choose the team colors."""
        dialog = ColorPickerDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            colors = dialog.get_colors()
            self.scoreboard.set_color(Team.LOCAL, colors["local"])
            self.scoreboard.set_color(Team.VISITOR, colors["visitor"])
            self._show_teams()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = GUIScoreBoard(find_overlay_folder())
    window.show()
    sys.exit(app.exec())
