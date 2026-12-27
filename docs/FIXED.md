# Fixed bugs

## 2026-12-27 · The build script deleted folders outside the project
**Symptom:** running `setup.py` would delete `../build` and `../dist`, whoever they belonged to. Found by reading it, never reproduced.
**Root cause:** its root was the parent of the project folder, and it removed both folders without checking them.
**Fix:** `build.py` deletes nothing itself; PyInstaller only replaces `dist/Scoreboard` in the project.
**How to avoid:** build every path from the project folder, and test that the folders next to it do not change.

## 2026-12-26 · Points animated in the overlay when nobody had scored
**Symptom:** in the compact and tv designs, after a new match, moving to set 2 animated its 0.
**Root cause:** the animation class is removed on `animationend`, which never fires on an element with `display: none`. The class stayed until the set was shown.
**Fix:** `overlay.js` does not mark hidden points, and clears the marks when the set or the design changes.
**How to avoid:** do not rely on `animationend` for elements that may be hidden.

## 2026-12-26 · The modern theme was never applied
**Symptom:** choosing the modern style did not apply its design.
**Root cause:** `modern.qss` had placeholders such as `{surface}` that nothing replaced, and Qt rejects the whole file when it cannot parse it.
**Fix:** `theme/theme.py` replaces every placeholder with a color of the current mode.
**How to avoid:** test that no placeholder reaches Qt and that Qt accepts every style and mode.

## 2026-12-26 · Points lost after the third set
**Symptom:** "Next set" went on to sets 4, 5 and 6; their points were on the screen, but not in the file or the overlay.
**Root cause:** the window and `FileWriter` each kept their own score and set, and only one of them had a limit.
**Fix:** `Match` is the only owner of the score, and the screen and the file follow it.
**How to avoid:** keep each piece of state in one place and notify the rest.

## 2026-12-26 · Match lost when the application was reopened
**Symptom:** opening the application deleted the names, colors and points of the last match.
**Root cause:** the window reset the saved state every time it opened.
**Fix:** the window restores the match in the file; an unreadable file is kept as `.bak`.
**How to avoid:** test closing and reopening the application with saved data.

## 2026-12-26 · The application did not start with an incomplete state file
**Symptom:** with `{}` in `scoreboard_state.json`, the application ended with a `KeyError`.
**Root cause:** the content of the file was used without checking it.
**Fix:** `filewriter.py` validates each field and uses its default if it is missing or wrong.
**How to avoid:** treat every file as untrusted input, including the ones written by the application.

## 2026-12-26 · The application did not start in a clean installation
**Symptom:** `ModuleNotFoundError: pyparsing`.
**Root cause:** `scoreboard.py` had `from pyparsing import Path` instead of `from pathlib import Path`, probably added by the editor. It worked only where that package was installed.
**Fix:** corrected the import.
**How to avoid:** review automatic imports; the workflow on GitHub installs only the declared packages.
