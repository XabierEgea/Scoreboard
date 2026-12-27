"""Tests for the build script, without running PyInstaller."""

import importlib
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

PROJECT = Path(__file__).parents[1]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A project in a folder with another name, next to other people's builds."""
    folder = tmp_path / "another name"
    files = {
        "overlay/index.html": "page",
        "overlay/styles/classic.css": "classic",
        "overlay/styles/my-club.css": "my club",
        "overlay/scoreboard_state.json": "my match",
        "overlay/scoreboard_state.json.tmp": "my match",
        "overlay/scoreboard_state.json.bak": "my match",
        "../build/keep.txt": "not ours",
        "../dist/keep.txt": "not ours",
    }
    for name, text in files.items():
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text)
    return folder


@pytest.fixture
def pyinstaller(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Replaces the PyInstaller process with one that works."""
    import build

    run = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(build.subprocess, "run", run)
    monkeypatch.setattr(build, "find_spec", Mock())
    return run


def option(command: list[str], name: str) -> list[str]:
    """Return every value given to an option of the command."""
    return [
        value for key, value in zip(command, command[1:], strict=False) if key == name
    ]


def test_importing_the_script_does_not_build(monkeypatch: pytest.MonkeyPatch) -> None:
    run = Mock()
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.delitem(sys.modules, "build", raising=False)

    importlib.import_module("build")

    run.assert_not_called()


def test_nothing_outside_the_project_changes(project: Path, pyinstaller: Mock) -> None:
    import build

    build.build(project)

    for name in ("build", "dist"):
        folder = project.parent / name
        assert [file.name for file in folder.iterdir()] == ["keep.txt"]
    command = pyinstaller.call_args.args[0]
    for name in ("--workpath", "--distpath", "--specpath"):
        [folder] = option(command, name)
        assert Path(folder).is_relative_to(project)


def test_the_overlay_is_next_to_the_executable(
    project: Path, pyinstaller: Mock
) -> None:
    import build

    app_folder = build.build(project)

    assert app_folder == project / "dist" / "Scoreboard"
    copied = {
        file.relative_to(app_folder).as_posix()
        for file in app_folder.rglob("*")
        if file.is_file()
    }
    assert copied == {
        "overlay/index.html",
        "overlay/styles/classic.css",
        "overlay/styles/my-club.css",
    }


def test_the_files_that_the_app_reads_are_included(pyinstaller: Mock) -> None:
    import build

    command = build.pyinstaller_command(PROJECT)

    data = dict(value.rsplit(":", 1) for value in option(command, "--add-data"))
    included = {Path(source): target for source, target in data.items()}
    assert included == {
        PROJECT / "translations": "translations",
        PROJECT / "theme" / "qss": "theme/qss",
    }
    assert all(source.is_dir() for source in included)
    assert Path(command[-1]) == PROJECT / "scoreboard.py"
    assert Path(command[-1]).is_file()
    [icon] = option(command, "--icon")
    assert Path(icon).is_file()


def test_the_executable_is_in_the_folder_that_gets_the_overlay(
    project: Path, pyinstaller: Mock
) -> None:
    import build

    app_folder = build.build(project)

    command = pyinstaller.call_args.args[0]
    [dist_folder] = option(command, "--distpath")
    # PyInstaller creates <distpath>/<name>/<name>.
    [name] = option(command, "--name")
    assert Path(dist_folder) / name == app_folder


def test_the_build_asks_nothing_and_creates_a_folder_without_console() -> None:
    import build

    command = build.pyinstaller_command(PROJECT)

    assert {"--noconfirm", "--onedir", "--windowed"} <= set(command)


def test_a_failed_build_does_not_copy_the_overlay(
    project: Path, pyinstaller: Mock
) -> None:
    import build

    pyinstaller.side_effect = subprocess.CalledProcessError(1, "pyinstaller")

    with pytest.raises(subprocess.CalledProcessError):
        build.build(project)

    assert not (project / "dist").exists()


def test_says_what_to_install_without_pyinstaller(
    project: Path, pyinstaller: Mock, monkeypatch: pytest.MonkeyPatch
) -> None:
    import build

    monkeypatch.setattr(build, "find_spec", Mock(return_value=None))

    with pytest.raises(SystemExit, match="requirements-dev.txt"):
        build.build(project)

    pyinstaller.assert_not_called()
