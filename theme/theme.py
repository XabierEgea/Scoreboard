"""Mode (dark or light) and style (modern or classic) of the application."""

import re
from pathlib import Path

from PySide6.QtWidgets import QApplication

from theme.colors_dark import DarkColors
from theme.colors_light import LightColors
from theme.palette import create_palette

MODES = ("dark", "light")
STYLES = ("modern", "classic")


def apply_theme(app: QApplication, mode="dark", style="modern"):
    """Apply theme to the application.

    Args:
        app (QApplication): The application instance
        mode (str): Theme mode ('dark' or 'light')
        style (str): Theme style ('modern' or 'classic')

    Raises:
        ValueError: If mode or style is not valid
    """
    if mode not in MODES:
        raise ValueError(f"Mode must be one of {MODES}, not {mode!r}")
    if style not in STYLES:
        raise ValueError(f"Style must be one of {STYLES}, not {style!r}")
    colors = DarkColors if mode == "dark" else LightColors

    app.setStyle("Fusion")
    app.setPalette(create_palette(colors))
    app.setStyleSheet(_load_stylesheet(style, colors))


def _load_stylesheet(style: str, colors: type) -> str:
    """Read a QSS file, replacing each {name} with the color it refers to."""
    qss = Path(__file__).parent / "qss" / f"{style}.qss"
    return re.sub(
        r"\{(\w+)\}",
        lambda match: getattr(colors, match[1].upper()),
        qss.read_text(encoding="utf-8"),
    )
