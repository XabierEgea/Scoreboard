"""Tests for the application theme."""

import re

import pytest
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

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
