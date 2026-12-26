"""Widgets, layout and texts of the main window."""

from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from theme.language_manager import language_manager

TITLE_FONT_SIZE = 18
NAME_FONT_SIZE = 14
SCORE_FONT_SIZE = 72
ADD_FONT_SIZE = 24
BUTTON_FONT_SIZE = 14

SPACING = 12


def _font(size: int, bold: bool = True) -> QFont:
    """Return the application font with another size and weight."""
    font = QFont()
    font.setPointSize(size)
    font.setBold(bold)
    return font


def _title() -> QLabel:
    label = QLabel()
    label.setFont(_font(TITLE_FONT_SIZE))
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


def _score() -> QLabel:
    label = QLabel()
    label.setFont(_font(SCORE_FONT_SIZE))
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return label


def _name_input() -> QLineEdit:
    name = QLineEdit()
    name.setFont(_font(NAME_FONT_SIZE, bold=False))
    name.setAlignment(Qt.AlignmentFlag.AlignCenter)
    return name


def _button(font_size: int = BUTTON_FONT_SIZE) -> QPushButton:
    """Return a button that fills its space but is never narrower than its text."""
    button = QPushButton()
    button.setFont(_font(font_size))
    button.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
    # Not on click: the space bar would repeat the last button pressed.
    button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    return button


def _team_controls(subtract: QPushButton, add: QPushButton) -> QHBoxLayout:
    """Place the buttons of a team side by side, with a wider "+1"."""
    layout = QHBoxLayout()
    layout.setSpacing(SPACING)
    layout.addWidget(subtract, 1)
    layout.addWidget(add, 2)
    return layout


def _set_controls(previous_set: QPushButton, next_set: QPushButton) -> QVBoxLayout:
    """Place the buttons that change the set one above the other."""
    layout = QVBoxLayout()
    layout.setSpacing(SPACING)
    layout.addWidget(previous_set)
    layout.addWidget(next_set)
    return layout


class ScoreboardUi:
    """Builds the main window and gives access to its widgets."""

    def __init__(self, window: QMainWindow, designs: Sequence[str]) -> None:
        """Create the widgets and place them in the window.

        Args:
            window: The window to fill.
            designs: Names of the overlay designs, for their menu.
        """
        self._window = window
        self._designs = designs
        self._create_widgets()
        self._create_menus()
        self._create_layout()
        self.statusbar = window.statusBar()
        self.retranslate()
        window.resize(960, 560)

    def _create_widgets(self) -> None:
        self.local_label = _title()
        self.local_team_name_input = _name_input()
        self.local_points_label = _score()
        self.add_local = _button(ADD_FONT_SIZE)
        self.subtract_local = _button()

        self.set_label = _title()
        self.set_number_label = _score()
        self.next_set = _button()
        self.previous_set = _button()

        self.visitor_label = _title()
        self.visitor_team_name_input = _name_input()
        self.visitor_points_label = _score()
        self.add_visitor = _button(ADD_FONT_SIZE)
        self.subtract_visitor = _button()

        self.reset = _button()

    def _create_menus(self) -> None:
        self.actionNewMatch = QAction(self._window)
        self.actionDark = QAction(self._window)
        self.actionLight = QAction(self._window)
        self.actionModern = QAction(self._window)
        self.actionClassic = QAction(self._window)
        self.actionColors = QAction(self._window)

        self.menuOptions = QMenu(self._window)
        self.menuMode = QMenu(self.menuOptions)
        self.menuStyle = QMenu(self.menuOptions)
        self.menuLanguage = QMenu(self.menuOptions)

        self.menuMode.addActions([self.actionDark, self.actionLight])
        self.menuStyle.addActions([self.actionModern, self.actionClassic])
        self.language_actions = {
            code: self.menuLanguage.addAction(name)
            for code, name in language_manager.get_available_languages().items()
        }

        self.menuDesign = QMenu(self.menuOptions)
        self.design_actions = {
            name: self.menuDesign.addAction(name) for name in self._designs
        }

        self.menuOptions.addAction(self.actionNewMatch)
        self.menuOptions.addSeparator()
        self.menuOptions.addMenu(self.menuDesign)
        self.menuOptions.addAction(self.actionColors)
        self.menuOptions.addSeparator()
        self.menuOptions.addMenu(self.menuMode)
        self.menuOptions.addMenu(self.menuStyle)
        self.menuOptions.addMenu(self.menuLanguage)
        self._window.menuBar().addMenu(self.menuOptions)

    def _create_layout(self) -> None:
        """Place the three cards in one grid, so their rows always line up.

        Each card takes three columns: its content and a margin on each side.
        """
        central = QWidget()
        # Takes the focus at startup, so typing does not change a team name.
        central.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        grid = QGridLayout(central)
        grid.setContentsMargins(SPACING * 2, SPACING, SPACING * 2, SPACING)
        grid.setSpacing(SPACING)

        cards = (
            (
                self.local_label,
                self.local_team_name_input,
                self.local_points_label,
                _team_controls(self.subtract_local, self.add_local),
            ),
            (
                self.set_label,
                None,
                self.set_number_label,
                _set_controls(self.previous_set, self.next_set),
            ),
            (
                self.visitor_label,
                self.visitor_team_name_input,
                self.visitor_points_label,
                _team_controls(self.subtract_visitor, self.add_visitor),
            ),
        )
        for index, (title, name, score, controls) in enumerate(cards):
            left, content, right = range(index * 3, index * 3 + 3)
            background = QFrame()
            background.setObjectName("card")
            grid.addWidget(background, 0, left, 6, 3)
            grid.addWidget(title, 1, content)
            if name:
                grid.addWidget(name, 2, content)
            grid.addWidget(score, 3, content)
            grid.addLayout(controls, 4, content)
            grid.setColumnStretch(content, 1)
            for margin in (left, right):
                grid.setColumnMinimumWidth(margin, SPACING)
        grid.setRowMinimumHeight(5, SPACING)
        grid.setRowStretch(3, 1)
        grid.addWidget(self.reset, 6, 0, 1, 9, Qt.AlignmentFlag.AlignRight)

        self._window.setCentralWidget(central)
        central.setFocus()

    def retranslate(self) -> None:
        """Write every text in the current language."""
        text = language_manager.get
        self._window.setWindowTitle("Scoreboard")

        self.menuOptions.setTitle(text("menu.options", "Options"))
        self.actionNewMatch.setText(text("menu.new_match", "New match"))
        self.menuMode.setTitle(text("menu.mode", "Mode"))
        self.actionDark.setText(text("menu.dark", "Dark"))
        self.actionLight.setText(text("menu.light", "Light"))
        self.menuStyle.setTitle(text("menu.style", "Style"))
        self.actionModern.setText(text("menu.modern", "Modern"))
        self.actionClassic.setText(text("menu.classic", "Classic"))
        self.actionColors.setText(text("menu.colors", "Colors"))
        self.menuLanguage.setTitle(text("menu.language", "Language"))
        self.menuDesign.setTitle(text("menu.design", "Overlay design"))
        for name, action in self.design_actions.items():
            # A design added by the user has no translation: show its file name.
            label = name[0].upper() + name[1:].replace("-", " ")
            action.setText(text(f"designs.{name}", label))

        self.local_label.setText(text("scoreboard.local", "LOCAL"))
        self.visitor_label.setText(text("scoreboard.visitor", "VISITOR"))
        self.set_label.setText(text("scoreboard.set", "SET"))
        for name_input in (self.local_team_name_input, self.visitor_team_name_input):
            name_input.setPlaceholderText(text("scoreboard.team_name", "Team name"))
        for button in (self.add_local, self.add_visitor):
            button.setText(text("scoreboard.add", "+1"))
        for button in (self.subtract_local, self.subtract_visitor):
            button.setText(text("scoreboard.subtract", "-1"))
        self.next_set.setText(text("scoreboard.next_set", "NEXT SET"))
        self.previous_set.setText(text("scoreboard.previous_set", "PREVIOUS SET"))
        self.reset.setText(text("scoreboard.reset", "RESET"))
