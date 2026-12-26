from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog, QDialog, QPushButton, QWidget

from gui_files.color_selector_wrapper import Ui_ColorSelectorWrapper
from theme.language_manager import language_manager
from theme.state import ThemeState


class ColorPickerDialog(QDialog):
    """Dialog for selecting team colors (local and visitor)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the color picker dialog.

        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.ui = Ui_ColorSelectorWrapper()
        self.ui.setupUi(self)

        # Picked colors stay here until the caller applies them
        self._local_color = ThemeState.local_color
        self._visitor_color = ThemeState.visitor_color

        # Local color button - connect to color picker
        self._update_button_color(self.ui.local_color_button, self._local_color)
        self.ui.local_color_button.clicked.connect(self._pick_local_color)

        # Visitor color button - connect to color picker
        self._update_button_color(self.ui.visitor_color_button, self._visitor_color)
        self.ui.visitor_color_button.clicked.connect(self._pick_visitor_color)

        # Connect Apply and Cancel buttons to dialog (not to UI)
        self.ui.apply_button.clicked.connect(self.accept)
        self.ui.cancel_button.clicked.connect(self.reject)

    def _update_button_color(self, button: QPushButton, color_hex: str) -> None:
        """Update button background color.

        Args:
            button: QPushButton to update
            color_hex: Hex color code
        """
        button.setStyleSheet(f"background-color: {color_hex}; border: 1px solid #333;")

    def _pick_local_color(self) -> None:
        """Open color picker dialog to select local team color."""
        dialog_title = language_manager.get(
            "color_picker.select_local", "Select Local Color"
        )
        color = QColorDialog.getColor(QColor(self._local_color), self, dialog_title)
        if color.isValid():
            self._local_color = color.name()
            self._update_button_color(self.ui.local_color_button, self._local_color)

    def _pick_visitor_color(self) -> None:
        """Open color picker dialog to select visitor team color."""
        dialog_title = language_manager.get(
            "color_picker.select_visitor", "Select Visitor Color"
        )
        color = QColorDialog.getColor(QColor(self._visitor_color), self, dialog_title)
        if color.isValid():
            self._visitor_color = color.name()
            self._update_button_color(self.ui.visitor_color_button, self._visitor_color)

    def get_colors(self) -> dict[str, str]:
        """Return the selected colors.

        Returns:
            Dictionary with 'local' and 'visitor' color codes
        """
        return {"local": self._local_color, "visitor": self._visitor_color}
