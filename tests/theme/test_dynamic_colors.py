"""Tests for the colors that depend on the teams."""

import itertools

import pytest
from PySide6.QtGui import QColor

from theme.dynamic_colors import button_colors, readable_text_color

# WCAG minimum for large text, which is what every button uses.
MINIMUM_CONTRAST = 3


def luminance(color: str) -> float:
    """Return the WCAG relative luminance of a color."""

    def linear(channel: float) -> float:
        if channel <= 0.04045:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    red, green, blue, _ = QColor(color).getRgbF()
    return 0.2126 * linear(red) + 0.7152 * linear(green) + 0.0722 * linear(blue)


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


@pytest.mark.parametrize(
    "background",
    ["#000000", "#ffffff", "#808080", "#E53935", "#1E88E5", "#FFFF00", "#2DFB4F"]
    + [f"#{level:02x}{level:02x}{level:02x}" for level in range(100, 200, 10)],
)
def test_text_is_readable_on_any_background(background: str) -> None:
    text = readable_text_color(background)

    assert contrast(text, background) >= MINIMUM_CONTRAST


@pytest.mark.parametrize(
    "background",
    ["#1E88E5", "#E53935", "#43A047", "#949494", "#959595", "#FFFF00", "#000000"],
)
def test_text_stays_readable_under_the_mouse(background: str) -> None:
    colors = button_colors(background)

    assert contrast(colors.text, colors.hover) >= MINIMUM_CONTRAST
    assert contrast(colors.text, colors.pressed) >= MINIMUM_CONTRAST


def test_uses_white_on_dark_and_black_on_light() -> None:
    assert readable_text_color("#101010") == "#FFFFFF"
    assert readable_text_color("#F0F0F0") == "#000000"


@pytest.mark.parametrize(
    "background", ["#000000", "#FFFFFF", "#101010", "#F5F7E6", "#1E88E5", "#FFFF00"]
)
def test_every_button_state_looks_different(background: str) -> None:
    colors = button_colors(background)
    states = [QColor(c) for c in (background, colors.hover, colors.pressed)]

    for first, second in itertools.combinations(states, 2):
        channels = zip(first.getRgb(), second.getRgb(), strict=True)
        assert max(abs(a - b) for a, b in channels) >= 10
    assert contrast(colors.text, colors.hover) >= MINIMUM_CONTRAST
    assert contrast(colors.text, colors.pressed) >= MINIMUM_CONTRAST
