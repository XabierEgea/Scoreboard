from collections.abc import Callable
from pathlib import Path

from PySide6 import QtWidgets, QtGui, QtCore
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
from PySide6 import QtUiTools
from PySide6.QtGui import QFont

from theme.theme import apply_theme
from theme.state import ThemeState
from theme.theme import apply_theme, setup_theme
from theme.dynamic_colors import apply_dynamic_colors, update_colors_from_dialog
from theme.language_manager import language_manager
from filewriter import DEFAULT_STATE, FileWriter
from match import Match, Team
from preferences import Preferences
from gui_files.scoreboard_wrapper import Ui_ScoreboardWrapper
from secondary_windows.color_picker_dialog import ColorPickerDialog



class GUIScoreBoard(QMainWindow):
    """Main scoreboard window that shows and controls a match."""
    
    def __init__(self, root_path):
        """Initialize the scoreboard window with UI setup and event connections.
        
        Args:
            root_path (str): Root path for file operations
        """
        super(GUIScoreBoard, self).__init__()
        self.preferences = Preferences()
        language_manager.set_language(self.preferences.get("language"))
        # Load UI file
        self.ui = Ui_ScoreboardWrapper()
        self.ui.setupUi(self)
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
        self._theme_state = ThemeState()

        self.ui.add_local.clicked.connect(lambda: self.match.add_point(Team.LOCAL))
        self.ui.add_visitor.clicked.connect(lambda: self.match.add_point(Team.VISITOR))
        self.ui.subtract_local.clicked.connect(
            lambda: self.match.subtract_point(Team.LOCAL)
        )
        self.ui.subtrac_visitor.clicked.connect(
            lambda: self.match.subtract_point(Team.VISITOR)
        )
        self.ui.next_set.clicked.connect(lambda: self.match.next_set())
        self.ui.previous_set.clicked.connect(lambda: self.match.previous_set())
        self.ui.reset.clicked.connect(lambda: self.match.reset())
        self.ui.actionNewMatch.triggered.connect(self.start_new_match)
        self.ui.actionColors.triggered.connect(self.open_color_picker)
        self.ui.local_team_name_input.textChanged.connect(
            lambda text: self.scoreboard.set_local_name(text)
        )
        self.ui.visitor_team_name_input.textChanged.connect(
            lambda text: self.scoreboard.set_visitor_name(text)
        )

        # Setup theme
        setup_theme(self.ui)
        self._apply_theme()
        self._setup_preference_menus()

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
        group = QActionGroup(self)
        for value, action in actions.items():
            action.setCheckable(True)
            action.setChecked(value == self.preferences.get(name))
            group.addAction(action)

        def choose(chosen: QAction) -> None:
            value = next(v for v, action in actions.items() if action == chosen)
            self.preferences.set(name, value)
            apply()

        group.triggered.connect(choose)

    def _apply_language(self) -> None:
        """Translate the window to the language in the preferences."""
        language_manager.set_language(self.preferences.get("language"))
        self.ui.retranslateUi(self)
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
        self._show_name(self.ui.local_team_name_input, "local", state)
        self._show_name(self.ui.visitor_team_name_input, "visitor", state)
        ThemeState.local_color = state["local"]["color"]
        ThemeState.visitor_color = state["visitor"]["color"]
        apply_dynamic_colors(self.ui)

    def _show_name(self, name_input: QLineEdit, team: str, state: dict) -> None:
        """Show a team name, leaving the input empty for the default one."""
        name = state[team]["name"]
        # The name comes from the file: do not save it again.
        with QSignalBlocker(name_input):
            name_input.setText("" if name == DEFAULT_STATE[team]["name"] else name)

    def start_new_match(self) -> None:
        """Clear points, names and colors, if the user confirms it."""
        if self._confirm_new_match():
            self.scoreboard.reset_scores(values="all")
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

    # ==============================================================================
    # Color Picker Methods
    # ==============================================================================

    def open_color_picker(self):
        """Open the color picker dialog to select team colors."""
        dialog = ColorPickerDialog(self)
        if dialog.exec() == QDialog.Accepted:
            colors = dialog.get_colors()
            # Pass FileWriter instance to persist colors to JSON
            update_colors_from_dialog(self.ui, colors, self.scoreboard)


if __name__ == '__main__':
    import sys

    root_path = Path(__file__).resolve().parent
    app = QApplication(sys.argv)
    window = GUIScoreBoard(root_path / "overlay")
    window.show()
    app.exec_()
