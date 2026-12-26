"""Tests for the application theme."""

import re

import pytest
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from theme.colors_dark import DarkColors
from theme.colors_light import LightColors
from theme.theme import MODES, STYLES, apply_theme


@pytest.mark.parametrize("style", STYLES)
@pytest.mark.parametrize("mode", MODES)
def test_stylesheet_has_no_unreplaced_placeholders(
    qapp: QApplication, mode: str, style: str
) -> None:
    apply_theme(qapp, mode=mode, style=style)

    assert qapp.styleSheet() != ""
    assert re.findall(r"\{\w+\}", qapp.styleSheet()) == []


@pytest.mark.parametrize("style", STYLES)
def test_modes_use_different_colors(qapp: QApplication, style: str) -> None:
    backgrounds = set()
    for mode in MODES:
        apply_theme(qapp, mode=mode, style=style)
        backgrounds.add(qapp.palette().color(QPalette.ColorRole.Window).name())

    assert len(backgrounds) == len(MODES)


def test_modern_stylesheet_follows_the_mode(qapp: QApplication) -> None:
    apply_theme(qapp, mode="dark", style="modern")
    dark = qapp.styleSheet()
    apply_theme(qapp, mode="light", style="modern")

    assert qapp.styleSheet() != dark


@pytest.mark.parametrize(
    ("mode", "style", "options"),
    [("blue", "modern", MODES), ("dark", "retro", STYLES)],
)
def test_unknown_option_error_lists_the_valid_ones(
    qapp: QApplication, mode: str, style: str, options: tuple[str, ...]
) -> None:
    with pytest.raises(ValueError) as error:
        apply_theme(qapp, mode=mode, style=style)

    assert all(option in str(error.value) for option in options)


@pytest.mark.parametrize("mode", MODES)
def test_palette_does_not_depend_on_the_system_theme(
    qapp: QApplication, mode: str
) -> None:
    """Without a value from the app, Qt may take these from the system."""
    apply_theme(qapp, mode=mode, style="modern")
    colors = qapp.palette()

    for role in (
        QPalette.ColorRole.PlaceholderText,
        QPalette.ColorRole.HighlightedText,
        QPalette.ColorRole.ToolTipBase,
        QPalette.ColorRole.ToolTipText,
    ):
        assert colors.isBrushSet(QPalette.ColorGroup.Active, role), role


@pytest.mark.parametrize("colors", [DarkColors, LightColors])
def test_cards_stand_out_from_the_background(colors: type) -> None:
    background = QColor(colors.BACKGROUND).lightness()

    assert abs(QColor(colors.SURFACE).lightness() - background) >= 12
    assert abs(QColor(colors.BORDER).lightness() - background) >= 20
