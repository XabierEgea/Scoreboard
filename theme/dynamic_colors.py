"""Colors of the buttons, which depend on the colors of the teams."""

from typing import NamedTuple

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QPushButton

from gui_files.scoreboard_ui import ScoreboardUi
from theme.state import ThemeState


def apply_dynamic_colors(ui: ScoreboardUi) -> None:
    """Paint the buttons of the main window with the colors in ThemeState.

    Args:
        ui: Widgets of the main window.
    """
    buttons_by_color = (
        (ThemeState.local_color, (ui.add_local, ui.subtract_local)),
        (ThemeState.visitor_color, (ui.add_visitor, ui.subtract_visitor)),
        (ThemeState.set_color, (ui.next_set, ui.previous_set)),
        (ThemeState.reset_color, (ui.reset,)),
    )
    for color, buttons in buttons_by_color:
        for button in buttons:
            _set_button_color(button, color)


def _set_button_color(button: QPushButton, color: str) -> None:
    """Paint a button, with a text that can be read on it."""
    colors = button_colors(color)
    button.setStyleSheet(f"""
        QPushButton {{
            background-color: {color};
            color: {colors.text};
        }}
        QPushButton:hover {{
            background-color: {colors.hover};
        }}
        QPushButton:pressed {{
            background-color: {colors.pressed};
        }}
    """)


class ButtonColors(NamedTuple):
    """Colors of a button that change with its background."""

    text: str
    hover: str
    pressed: str


def button_colors(background: str) -> ButtonColors:
    """Return the colors of a button that keep its text readable in every state.

    Args:
        background: Hex color code
    """
    text = readable_text_color(background)
    # Move away from the text color, so the contrast never drops.
    toward = "#000000" if text == "#FFFFFF" else "#FFFFFF"
    if _difference(background, _mix(background, toward, 0.15)) < 10:
        # Almost black or white: no room left there, but plenty of contrast.
        toward = text
    return ButtonColors(
        text, _mix(background, toward, 0.15), _mix(background, toward, 0.35)
    )


def _mix(color: str, other: str, amount: float) -> str:
    """Return a color with an amount, from 0 to 1, of another one."""
    channels = zip(QColor(color).getRgb()[:3], QColor(other).getRgb()[:3], strict=True)
    return QColor(*(round(a + (b - a) * amount) for a, b in channels)).name()


def _difference(color: str, other: str) -> int:
    """Return the largest difference between the channels of two colors."""
    channels = zip(QColor(color).getRgb(), QColor(other).getRgb(), strict=True)
    return max(abs(a - b) for a, b in channels)


def readable_text_color(background: str) -> str:
    """Return white if it can be read on the background, or black if not.

    White is preferred because it looks better on the team colors. A contrast
    of 3 is the WCAG minimum for large text, which every button uses.

    Args:
        background: Hex color code
    """
    white_contrast = 1.05 / (_luminance(background) + 0.05)
    return "#FFFFFF" if white_contrast >= 3 else "#000000"


def _luminance(hex_color: str) -> float:
    """Return the WCAG relative luminance, from 0 (black) to 1 (white)."""
    red, green, blue = (
        channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        for channel in QColor(hex_color).getRgbF()[:3]
    )
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue
