"""Builds the executable: dist/Scoreboard, a folder that works without Python.

It only runs on the operating system where it is built; see README.md.

PyInstaller replaces dist/Scoreboard on every build. Nothing outside build/ and
dist/ in the project is changed.
"""

import shutil
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

APP_NAME = "Scoreboard"

# Read by the application from inside the package. The overlay is not here: it
# goes next to the executable, where OBS and the user can find it.
DATA_FOLDERS = ("translations", "theme/qss")


def pyinstaller_command(project: Path) -> list[str]:
    """Return the command that packages the application.

    Args:
        project: Folder of the project.
    """
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--name",
        APP_NAME,
        "--icon",
        str(project / "assets" / "icon.ico"),
        "--workpath",
        str(project / "build"),
        "--specpath",
        str(project / "build"),
        "--distpath",
        str(project / "dist"),
    ]
    for folder in DATA_FOLDERS:
        command += ["--add-data", f"{project / folder}:{folder}"]
    return [*command, str(project / "scoreboard.py")]


def build(project: Path) -> Path:
    """Build the executable and copy the overlay next to it.

    Args:
        project: Folder of the project.

    Returns:
        The folder of the built application.

    Raises:
        SystemExit: If PyInstaller is not installed.
        subprocess.CalledProcessError: If PyInstaller fails.
    """
    if find_spec("PyInstaller") is None:
        raise SystemExit(
            "PyInstaller is missing. Install the packages in requirements-dev.txt"
        )
    subprocess.run(pyinstaller_command(project), check=True, cwd=project)

    app_folder = project / "dist" / APP_NAME
    shutil.copytree(
        project / "overlay",
        app_folder / "overlay",
        # The match of whoever builds it.
        ignore=shutil.ignore_patterns("scoreboard_state.json*"),
    )
    return app_folder


if __name__ == "__main__":
    print(f"Built in {build(Path(__file__).resolve().parent)}")
