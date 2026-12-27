# Scoreboard

[![Tests](https://github.com/XabierEgea/Scoreboard/actions/workflows/tests.yml/badge.svg)](https://github.com/XabierEgea/Scoreboard/actions/workflows/tests.yml)

**English** · [Español](README.es.md)

A live scoreboard for **Basque pelota** broadcasts with OBS Studio. A desktop application controls the match, and a transparent overlay shows it on the stream.

![The application adds points and changes the design, and the overlay follows](docs/images/demo-en.gif)

- **Rules included:** pala, with two sets of 15 points and a third one of 10.
- **Four overlay designs**, changed live from the menu. A new one is just a CSS file.
- **Nothing is lost:** if the application closes, the match continues where it was.
- **Readable with any team color**, on the buttons and on the overlay.
- **Dark and light mode**, in English and Spanish.
- **Everything stays on your computer:** no accounts and no internet connection needed.

> **Status: beta.** It works for pala matches. Other sports and control from a phone are planned.

## Overlay designs

| Classic | Compact |
|---|---|
| ![Table with every set](docs/images/design-classic.png) | ![Small box for a corner](docs/images/design-compact.png) |
| **Television** | **Frontón** |
| ![Wide bar for the bottom of the screen](docs/images/design-tv.png) | ![Green board inspired by the pelota court](docs/images/design-fronton.png) |

Choose one in **Options > Overlay design**. To see them all with sample data, open `overlay/preview.html` in a browser.

**Make your own:** add a CSS file to `overlay/styles/` and restart the application. Use only letters without accents, digits and hyphens in its name. The HTML is the same for every design, and `overlay/base.css` explains the variables you can use.

## Getting started

You need Python 3.11 or later.

```bash
git clone https://github.com/XabierEgea/Scoreboard.git
cd Scoreboard
pip install -r requirements.txt
python scoreboard.py
```

The application starts in Spanish. To change it, choose **Opciones > Idioma > English**; it remembers your choice.

### Add the overlay to OBS

Open the application at least once, and then:

1. In **Sources**, click **+** and choose **Browser**.
2. Check **Local file** and select `overlay/index.html`.
3. Set the size to 800 × 200 and click **OK**.

The overlay follows every change in about half a second.

## The application

![Main window in dark and light mode](docs/images/window-en.png)

- **RESET** sets the points to zero and keeps the names and colors.
- **Options > New match** also clears the names and colors.
- **Options > Colors** changes the color of each team.

## How it works

```
Desktop application  →  overlay/scoreboard_state.json  →  Overlay in OBS
```

The two parts only share a JSON file: the application writes it after each change, and the overlay reads it twice per second. The rules of the match are in a class that does not depend on the window or on files, so other controls can be added without changing it.

[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) has the map of the code, and [docs/decisions/](docs/decisions/) the reasons behind the design (in Spanish).

## Development

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

The tests cover the rules, the saved file, the window and the overlay, which runs in a real browser. GitHub runs them on every push.

### Build the executable

```bash
python build.py
```

The result is in `dist/Scoreboard/` and works without installing Python. Copy the **whole folder** to a place where files can be written, because the match is saved inside. In OBS, select the `overlay/index.html` next to the executable.

- **Close the application** before building again. The whole `dist/Scoreboard/` folder is replaced, with any match and designs inside.
- **It only works on the system where it is built:** build it on Windows to use it on Windows. macOS is not supported.
- **On Linux**, the other computer needs the same version of glibc or a newer one. With X11 it also needs the Qt libraries for X11 (such as `libxcb-cursor0`), unless they were installed where it was built.

## License

[MIT](LICENSE). The Inter font in `overlay/fonts/` has its own license, the [SIL Open Font License](overlay/fonts/LICENSE.txt).
