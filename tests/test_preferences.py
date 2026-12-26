"""Tests for the user preferences."""

import pytest
from preferences import Preferences

DEFAULTS = {"mode": "dark", "style": "modern", "language": "es"}


@pytest.mark.parametrize(("name", "default"), DEFAULTS.items())
def test_starts_with_the_defaults(name: str, default: str) -> None:
    assert Preferences().get(name) == default


@pytest.mark.parametrize(
    ("name", "value"), [("mode", "light"), ("style", "classic"), ("language", "en")]
)
def test_remembers_a_choice(name: str, value: str) -> None:
    Preferences().set(name, value)

    assert Preferences().get(name) == value


@pytest.mark.parametrize(("name", "default"), DEFAULTS.items())
def test_invalid_saved_value_becomes_the_default(name: str, default: str) -> None:
    Preferences().set(name, "unknown")

    assert Preferences().get(name) == default
