"""Tests for the user preferences."""

import logging
from pathlib import Path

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


def test_logs_a_preference_that_cannot_be_saved(
    isolated_preferences: Path, caplog: pytest.LogCaptureFixture
) -> None:
    # A file where the folder should be makes the write fail for any user.
    (isolated_preferences / "Scoreboard").write_text("")

    with caplog.at_level(logging.WARNING):
        Preferences().set("mode", "light")

    assert "mode" in caplog.text


def test_does_not_log_a_successful_save(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING):
        Preferences().set("mode", "light")

    assert caplog.text == ""


def test_a_past_failure_is_not_logged_again(
    isolated_preferences: Path, caplog: pytest.LogCaptureFixture
) -> None:
    preferences = Preferences()
    obstacle = isolated_preferences / "Scoreboard"
    obstacle.write_text("")
    preferences.set("mode", "light")
    obstacle.unlink()
    caplog.clear()

    preferences.set("mode", "light")

    assert caplog.text == ""
    assert Preferences().get("mode") == "light"
