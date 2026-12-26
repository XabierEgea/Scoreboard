from pathlib import Path

from PySide6 import QtWidgets, QtGui, QtCore
from PySide6.QtWidgets import QMainWindow, QApplication, QDialog, QLabel
from PySide6 import QtUiTools
from PySide6.QtGui import QFont

from theme.theme import apply_theme
from theme.state import ThemeState
from theme.theme import apply_theme, setup_theme
from theme.dynamic_colors import apply_dynamic_colors, update_colors_from_dialog
from theme.language_manager import language_manager
from filewriter import FileWriter
from match import Match, Team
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
        # Load UI file
        self.ui = Ui_ScoreboardWrapper()
        self.ui.setupUi(self)
        self.match = Match()
        # A permanent widget: menu hints would erase a showMessage() text.
        self.save_warning = QLabel()
        self.ui.statusbar.addPermanentWidget(self.save_warning)
        self.scoreboard = FileWriter(root_path, on_save=self._show_save_result)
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
        self.ui.actionColors.triggered.connect(self.open_color_picker)
        self.ui.local_team_name_input.textChanged.connect(
            lambda text: self.scoreboard.set_local_name(text)
        )
        self.ui.visitor_team_name_input.textChanged.connect(
            lambda text: self.scoreboard.set_visitor_name(text)
        )

        self.match.subscribe(self._show_match)
        self.match.subscribe(self._save_match)
        self._show_match()

        # Setup theme
        setup_theme(self.ui)
        # Apply dynamic colors
        apply_dynamic_colors(self.ui)

        self.scoreboard.reset_scores(values="all")
       
    def _show_save_result(self, saved: bool) -> None:
        """Warn in the status bar while the state cannot be saved.
        
        Args:
            saved: Whether the last save worked
        """
        text = "" if saved else language_manager.get(
            "scoreboard.save_error", "Could not save: the overlay is not up to date"
        )
        self.save_warning.setText(text)

    def _show_match(self) -> None:
        """Show the current set and its points."""
        self.ui.local_points_label.setText(str(self.match.score(Team.LOCAL)))
        self.ui.visitor_points_label.setText(str(self.match.score(Team.VISITOR)))
        self.ui.set_number_label.setText(str(self.match.current_set))

    def _save_match(self) -> None:
        """Write the points of every set to the state file."""
        self.scoreboard.set_scores(
            local=self.match.sets(Team.LOCAL), visitor=self.match.sets(Team.VISITOR)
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
    
    def set_language(self, language_code: str):
        """Change the application language and update the UI.
        
        Args:
            language_code (str): Language code (e.g., 'es', 'en')
        """
        if language_manager.set_language(language_code):
            # Retranslate UI elements
            self.ui.retranslateUi(self)


if __name__ == '__main__':
    import sys

    root_path = Path(__file__).resolve().parent
    app = QApplication(sys.argv)
    apply_theme(app, mode="dark", style="classic")
    
    window = GUIScoreBoard(root_path / "overlay")
    window.show()
    app.exec_()
