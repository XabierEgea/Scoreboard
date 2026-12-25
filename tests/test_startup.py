"""Smoke tests: the application starts with only its declared dependencies."""

import sys
from pathlib import Path

import pytest
from pytestqt.qtbot import QtBot


def test_main_window_starts_without_pyparsing(
    qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The window opens and writes its state file without undeclared packages."""
    # A None entry makes any "import pyparsing" fail, even if it is installed.
    monkeypatch.setitem(sys.modules, "pyparsing", None)
    monkeypatch.delitem(sys.modules, "scoreboard", raising=False)

    from scoreboard import GUIScoreBoard

    window = GUIScoreBoard(tmp_path)
    qtbot.addWidget(window)

    assert window.ui.set_number_label.text() == "1"
    assert (tmp_path / "scoreboard_state.json").exists()
