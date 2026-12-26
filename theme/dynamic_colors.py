from typing import NamedTuple

from PySide6.QtGui import QColor

from theme.state import ThemeState


def apply_dynamic_colors(ui):
    """Apply dynamic colors to UI elements.
    
    Args:
        ui: UI object with button references
    """
    _apply_button_colors(ui)


def _apply_button_colors(ui):
    """Apply dynamic colors to buttons based on their role.
    
    Args:
        ui: UI object with button references
    """
    # Local team buttons
    _set_button_color(ui.add_local, ThemeState.local_color)
    _set_button_color(ui.subtract_local, ThemeState.local_color)
    
    # Visitor team buttons
    _set_button_color(ui.add_visitor, ThemeState.visitor_color)
    _set_button_color(ui.subtrac_visitor, ThemeState.visitor_color)
    
    # Set buttons
    _set_button_color(ui.next_set, ThemeState.set_color)
    _set_button_color(ui.previous_set, ThemeState.set_color)
    
    # Reset button
    _set_button_color(ui.reset, ThemeState.reset_color)


def _set_button_color(button, color):
    """Apply color to a specific button.
    
    Args:
        button: QPushButton to apply color to
        color (str): Hex color code
    """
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
    change = _darken_color if text == "#FFFFFF" else _lighten_color
    return ButtonColors(text, change(background, 15), change(background, 35))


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


def _lighten_color(hex_color, amount):
    """Lighten a hex color.
    
    Args:
        hex_color (str): Hex color code
        amount (int): Amount to lighten (0-100)
        
    Returns:
        str: Lightened hex color code
    """
    color = QColor(hex_color)
    color = color.lighter(100 + amount)
    return color.name()


def _darken_color(hex_color, amount):
    """Darken a hex color.
    
    Args:
        hex_color (str): Hex color code
        amount (int): Amount to darken (0-100)
        
    Returns:
        str: Darkened hex color code
    """
    color = QColor(hex_color)
    color = color.darker(100 + amount)
    return color.name()


def update_colors_from_dialog(ui, colors_dict, file_writer=None):
    """Update colors from dialog and apply changes.
    
    Args:
        ui: UI object to update
        colors_dict (dict): Dictionary with 'local' and 'visitor' colors
        file_writer: FileWriter instance to persist colors (optional)
    """
    ThemeState.local_color = colors_dict["local"]
    ThemeState.visitor_color = colors_dict["visitor"]
    apply_dynamic_colors(ui)
    
    # Update the JSON state file if FileWriter is provided
    if file_writer:
        file_writer.set_local_color(ThemeState.local_color)
        file_writer.set_visitor_color(ThemeState.visitor_color)
