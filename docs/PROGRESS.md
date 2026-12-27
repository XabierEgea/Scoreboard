# Progress

## 2026-12-27 · chore/project-setup · Project review and portfolio version
**Done**
- Reviewed the whole project and wrote the requirements in `REQUISITOS.md`, in 10 stages; all of them are done except R7.
- Moved the match rules to `match.py`, made the state file safe and restored the last match on startup.
- Rewrote the main window, with working themes, a language menu and remembered preferences.
- Rebuilt the overlay so a design is only a CSS file: classic, compact, tv and fronton, with a menu and a preview page.
- Replaced `setup.py` with `build.py`; the Linux executable starts, saves and restores the match.
- Added the tests, the GitHub workflow, the MIT license, the architecture map and the README in English and Spanish.

**Decisions**
- `Match` owns the score and notifies its listeners: [ADR 001](decisions/001-match-dueno-del-marcador.md).
- The overlay goes next to the executable: [ADR 002](decisions/002-overlay-junto-al-ejecutable.md).
- Pala is played with two sets of 15 points and a third one of 10; configurable rules are left for later (X1).
- The main window is written by hand in Python because its `.ui` file no longer exists.
- The font Inter is included, so the overlay looks the same on every computer.
- The overlay tests run in QtWebEngine: it comes with PySide6, so no other browser is needed.
- The README images use the real window and overlay with the names "Team 1" and "Team 2".

**State:** working, tests passing (248)
**Open:** the GitHub workflow has never run (R7); the executable is not tested on Windows or on Linux with X11.
**Next**
- Push the branch and check the workflow; tick R7 when it passes.
- Merge into `main`, so the README and its badge are visible.
- Build and test the executable on Windows.
- Choose the first item of "Futuro" in `REQUISITOS.md`.
