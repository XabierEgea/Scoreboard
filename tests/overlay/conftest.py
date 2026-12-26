"""Opens the real overlay in the browser included in PySide6."""

import functools
import json
import os
import shutil
import threading
from collections.abc import Callable, Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from pytestqt.qtbot import QtBot

# There is no graphics card without a display. Read when the browser starts.
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")

# Qt requires this import before the QApplication is created.
from PySide6.QtCore import QEvent, QUrl  # noqa: E402
from PySide6.QtWebEngineCore import QWebEngineScript  # noqa: E402
from PySide6.QtWebEngineWidgets import QWebEngineView  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

OVERLAY = Path(__file__).parents[2] / "overlay"

# Runs before the page, to notice the animations of its first render too.
RECORD_ANIMATIONS = """
window.animated = [];
document.addEventListener("animationstart", (event) =>
  window.animated.push(event.target.textContent));
"""


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args: object) -> None:
        """Keep the requests out of the test output."""


class OverlayPage:
    """The overlay in a browser, with its own copy of the files."""

    def __init__(self, qtbot: QtBot, folder: Path, port: int) -> None:
        self._qtbot = qtbot
        self._address = f"http://127.0.0.1:{port}"
        self.folder = folder
        self.view = QWebEngineView()
        self.view.resize(800, 200)
        qtbot.addWidget(self.view)
        script = QWebEngineScript()
        script.setSourceCode(RECORD_ANIMATIONS)
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
        script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        self.view.page().scripts().insert(script)

    def write_text(self, text: str) -> None:
        """Replace the state file in one step, as the application does."""
        temp_file = self.folder / "state.tmp"
        temp_file.write_text(text, encoding="utf-8")
        os.replace(temp_file, self.folder / "scoreboard_state.json")

    def write(self, state: dict[str, Any]) -> None:
        self.write_text(json.dumps(state))

    def open(self, file: str = "index.html") -> None:
        with self._qtbot.waitSignal(self.view.loadFinished, timeout=15000):
            self.view.load(QUrl(f"{self._address}/{file}"))
        self.view.show()

    def run(self, script: str) -> Any:
        """Run a JavaScript expression in the page and return its value."""
        results: list[str] = []
        self.view.page().runJavaScript(f"JSON.stringify({script})", 0, results.append)
        self._qtbot.waitUntil(lambda: bool(results), timeout=5000)
        return json.loads(results[0]) if results[0] else None

    def wait_for(self, script: str, expected: object) -> None:
        """Wait until an expression has a value: the page checks every 500 ms."""

        def check() -> None:
            assert self.run(script) == expected

        self._qtbot.waitUntil(check, timeout=5000)

    def wait_for_updates(self) -> None:
        """Wait long enough for the page to have read the file twice."""
        self._qtbot.wait(1200)


@pytest.fixture
def overlay_folder(tmp_path: Path) -> Path:
    folder = tmp_path / "overlay"
    shutil.copytree(
        OVERLAY, folder, ignore=shutil.ignore_patterns("scoreboard_state.json*")
    )
    return folder


@pytest.fixture
def page(qtbot: QtBot, overlay_folder: Path) -> Iterator[OverlayPage]:
    handler = functools.partial(QuietHandler, directory=str(overlay_folder))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page = OverlayPage(qtbot, overlay_folder, server.server_port)
    yield page
    # Qt complains if the browser is still open when the application ends.
    page.view.close()
    page.view.deleteLater()
    QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    server.shutdown()
    server.server_close()


@pytest.fixture
def open_overlay(page: OverlayPage) -> Callable[[dict[str, Any]], OverlayPage]:
    """Open the overlay and wait until it shows the state."""

    def _open(state: dict[str, Any]) -> OverlayPage:
        page.write(state)
        page.open()
        page.wait_for(
            "document.querySelector('.team.local .name').textContent",
            state["local"]["name"],
        )
        page.wait_for(
            "document.querySelector('link.design')?.href.split('/').pop()",
            f"{state['style']}.css",
        )
        return page

    return _open
