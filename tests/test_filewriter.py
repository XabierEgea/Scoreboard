"""Tests for the scoreboard state persistence."""

import json
import os
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest

from filewriter import FileWriter

DEFAULT_STATE: dict[str, Any] = {
    "local": {"name": "LOCAL", "color": "#E53935", "sets": [0, 0, 0]},
    "visitor": {"name": "VISITOR", "color": "#1E88E5", "sets": [0, 0, 0]},
    "style": "modern",
    "current_set": 1,
}
SAVED_STATE: dict[str, Any] = {
    "local": {"name": "Team 1", "color": "#FF0000", "sets": [15, 9, 0]},
    "visitor": {"name": "Aurrera", "color": "#00FF00", "sets": [12, 15, 3]},
    "style": "classic",
    "current_set": 3,
}


@pytest.fixture
def state_file(tmp_path: Path) -> Path:
    return tmp_path / "scoreboard_state.json"


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data), encoding="utf-8")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fail_halfway(_data: object, file: Any, **_kwargs: object) -> None:
    """Stand in for json.dump on a disk that fills up during the write."""
    file.write('{"local": ')
    raise OSError(28, "No space left on device")


# Loading


def test_uses_defaults_when_file_is_missing(tmp_path: Path) -> None:
    assert FileWriter(tmp_path).get_state() == DEFAULT_STATE


def test_loads_a_valid_file_unchanged(tmp_path: Path, state_file: Path) -> None:
    write_json(state_file, SAVED_STATE)

    assert FileWriter(tmp_path).get_state() == SAVED_STATE


def test_loads_a_file_saved_with_a_bom(tmp_path: Path, state_file: Path) -> None:
    """Some Windows editors add a byte order mark when saving."""
    state_file.write_text(json.dumps(SAVED_STATE), encoding="utf-8-sig")

    assert FileWriter(tmp_path).get_state() == SAVED_STATE


@pytest.mark.parametrize(
    "content", [b"", b'{"local": ', b"\xff\xfe\x00", b"[]", b"null", b"3"]
)
def test_uses_defaults_when_content_is_unusable(
    tmp_path: Path, state_file: Path, content: bytes
) -> None:
    state_file.write_bytes(content)

    assert FileWriter(tmp_path).get_state() == DEFAULT_STATE


def test_completes_an_empty_object(tmp_path: Path, state_file: Path) -> None:
    write_json(state_file, {})

    assert FileWriter(tmp_path).get_state() == DEFAULT_STATE


def test_completes_only_the_missing_fields(tmp_path: Path, state_file: Path) -> None:
    write_json(state_file, {"local": {"name": "Team 1", "sets": [9, 0, 0]}})

    state = FileWriter(tmp_path).get_state()

    assert state["local"] == {"name": "Team 1", "color": "#E53935", "sets": [9, 0, 0]}
    assert state["visitor"] == DEFAULT_STATE["visitor"]
    assert state["style"] == "modern"


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("sets", [9, -1, 4], [9, 0, 4]),
        ("sets", [9, "7", None], [9, 0, 0]),
        ("sets", [9, True, 2.5], [9, 0, 0]),
        ("sets", [9, 8], [9, 8, 0]),
        ("sets", [9, 8, 7, 6], [9, 8, 7]),
        ("sets", "987", [0, 0, 0]),
        ("name", 5, "LOCAL"),
        ("name", "", "LOCAL"),
        ("color", "red; }", "#E53935"),
        ("color", None, "#E53935"),
    ],
)
def test_replaces_only_the_invalid_value(
    tmp_path: Path, state_file: Path, field: str, value: object, expected: object
) -> None:
    write_json(
        state_file, {**SAVED_STATE, "local": {**SAVED_STATE["local"], field: value}}
    )

    state = FileWriter(tmp_path).get_state()

    assert state == {**SAVED_STATE, "local": {**SAVED_STATE["local"], field: expected}}


@pytest.mark.parametrize("value", [0, 4, -1, "2", 1.0, True, None])
def test_invalid_current_set_becomes_the_first(
    tmp_path: Path, state_file: Path, value: object
) -> None:
    write_json(state_file, {**SAVED_STATE, "current_set": value})

    assert FileWriter(tmp_path).get_state() == {**SAVED_STATE, "current_set": 1}


def test_file_without_current_set_keeps_the_points(
    tmp_path: Path, state_file: Path
) -> None:
    """Files saved by older versions do not have the field."""
    old_state = {k: v for k, v in SAVED_STATE.items() if k != "current_set"}
    write_json(state_file, old_state)

    assert FileWriter(tmp_path).get_state() == {**SAVED_STATE, "current_set": 1}


# Saving


def test_changes_survive_a_reload(tmp_path: Path) -> None:
    writer = FileWriter(tmp_path)
    writer.set_scores(local=[15, 0, 0], visitor=[0, 0, 7], current_set=3)
    writer.set_local_name("Team 1")
    writer.set_visitor_name("Aurrera")
    writer.set_local_color("#FF0000")
    writer.set_visitor_color("#00FF00")
    writer.set_style("classic")

    assert FileWriter(tmp_path).get_state() == {
        "local": {"name": "Team 1", "color": "#FF0000", "sets": [15, 0, 0]},
        "visitor": {"name": "Aurrera", "color": "#00FF00", "sets": [0, 0, 7]},
        "style": "classic",
        "current_set": 3,
    }


def test_keeps_accented_names(tmp_path: Path) -> None:
    writer = FileWriter(tmp_path)
    writer.set_local_name("Iruña")
    writer.set_visitor_name("Peña Ágora")

    state = FileWriter(tmp_path).get_state()

    assert state["local"]["name"] == "Iruña"
    assert state["visitor"]["name"] == "Peña Ágora"


def test_empty_name_falls_back_to_the_default(tmp_path: Path, state_file: Path) -> None:
    write_json(state_file, SAVED_STATE)
    writer = FileWriter(tmp_path)

    writer.set_local_name("")
    writer.set_visitor_name("")

    saved = read_json(state_file)
    assert saved["local"]["name"] == "LOCAL"
    assert saved["visitor"]["name"] == "VISITOR"


def test_score_reset_keeps_names_and_colors(tmp_path: Path, state_file: Path) -> None:
    write_json(state_file, SAVED_STATE)

    FileWriter(tmp_path).reset_scores()

    assert read_json(state_file) == {
        "local": {**SAVED_STATE["local"], "sets": [0, 0, 0]},
        "visitor": {**SAVED_STATE["visitor"], "sets": [0, 0, 0]},
        "style": "classic",
        "current_set": 1,
    }


def test_full_reset_restores_both_teams(tmp_path: Path, state_file: Path) -> None:
    write_json(state_file, SAVED_STATE)

    FileWriter(tmp_path).reset_scores(values="all")

    # The style belongs to the overlay, not to the match, so it is kept.
    assert read_json(state_file) == {**DEFAULT_STATE, "style": "classic"}


def test_returned_state_is_independent(tmp_path: Path) -> None:
    writer = FileWriter(tmp_path)

    state = writer.get_state()
    state["local"]["name"] = "Changed"
    state["local"]["sets"][0] = 99

    assert writer.get_state() == DEFAULT_STATE


# Save failures


def test_failed_write_keeps_the_previous_file(tmp_path: Path, state_file: Path) -> None:
    write_json(state_file, SAVED_STATE)
    writer = FileWriter(tmp_path)

    with patch("filewriter.json.dump", side_effect=fail_halfway):
        writer.set_scores(local=[3, 0, 0], visitor=[0, 0, 0], current_set=1)

    assert read_json(state_file) == SAVED_STATE
    assert list(tmp_path.iterdir()) == [state_file]


def test_retries_when_the_file_is_briefly_locked(
    tmp_path: Path, state_file: Path
) -> None:
    """On Windows, replacing the file fails while the overlay is reading it."""
    writer = FileWriter(tmp_path)
    real_replace = os.replace
    attempts: list[object] = []

    def locked_once(source: Any, target: Any) -> None:
        attempts.append(source)
        if len(attempts) == 1:
            raise PermissionError(13, "File in use")
        real_replace(source, target)

    with patch("os.replace", side_effect=locked_once):
        writer.set_scores(local=[3, 0, 0], visitor=[0, 0, 0], current_set=1)

    assert len(attempts) == 2
    assert read_json(state_file)["local"]["sets"] == [3, 0, 0]


def test_reports_failure_when_the_file_stays_locked(
    tmp_path: Path, state_file: Path
) -> None:
    write_json(state_file, SAVED_STATE)
    results: list[bool] = []
    writer = FileWriter(tmp_path, on_save=results.append)

    with (
        patch("os.replace", side_effect=PermissionError(13, "File in use")),
        patch("time.sleep"),
    ):
        writer.set_scores(local=[3, 0, 0], visitor=[0, 0, 0], current_set=1)

    assert results == [False]
    assert read_json(state_file) == SAVED_STATE
    assert list(tmp_path.iterdir()) == [state_file]
