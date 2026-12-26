"""Tests for the OBS overlay, run in a real browser."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

DESIGNS = sorted(
    file.stem for file in (Path(__file__).parents[2] / "overlay/styles").glob("*.css")
)

OpenOverlay = Callable[[dict[str, Any]], Any]

NAMES = "[...document.querySelectorAll('.team .name')].map(e => e.textContent)"
SCORES = (
    "[...document.querySelectorAll('.team')].map(team =>"
    " [...team.querySelectorAll('.score')].map(e => e.textContent))"
)
CURRENT = (
    "['.header .set', '.team.local .score', '.team.visitor .score'].map(selector =>"
    " [...document.querySelectorAll(selector)].flatMap((e, i) =>"
    " e.classList.contains('current') ? [i + 1] : []))"
)
INTER_LOADED = [["Inter", "loaded"]]
ACCENT = "getComputedStyle(document.documentElement).getPropertyValue('--test').trim()"


def make_state(**changes: Any) -> dict[str, Any]:
    return {
        "local": {"name": "Iruña", "color": "#E53935", "sets": [15, 4, 0]},
        "visitor": {"name": "Peña Ágora", "color": "#1E88E5", "sets": [9, 7, 0]},
        "style": "classic",
        "current_set": 2,
    } | changes


def style_of(selector: str, name: str) -> str:
    return f"getComputedStyle(document.querySelector({selector!r})).{name}"


def rgb(css_color: str) -> list[int]:
    """Turn "rgb(1, 2, 3)" into [1, 2, 3]."""
    values = css_color.removeprefix("rgb(").removesuffix(")")
    return [int(value) for value in values.split(",")]


def luminance(color: list[int]) -> float:
    linear = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        for c in (channel / 255 for channel in color)
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(first: list[int], second: list[int]) -> float:
    lighter, darker = sorted((luminance(first), luminance(second)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


# Data


def test_shows_the_names_points_and_colors(open_overlay: OpenOverlay) -> None:
    page = open_overlay(make_state())

    assert page.run(NAMES) == ["Iruña", "Peña Ágora"]
    assert page.run(SCORES) == [["15", "4", "0"], ["9", "7", "0"]]
    for team, color in (
        ("local", "rgb(229, 57, 53)"),
        ("visitor", "rgb(30, 136, 229)"),
    ):
        assert page.run(style_of(f".team.{team} .name", "backgroundColor")) == color


def test_shows_changes_without_reloading(open_overlay: OpenOverlay) -> None:
    page = open_overlay(make_state())
    page.run("window.notReloaded = true")

    page.write(
        make_state(local={"name": "Team 1", "color": "#00FF00", "sets": [15, 5, 0]})
    )

    page.wait_for(NAMES, ["Team 1", "Peña Ágora"])
    assert page.run(SCORES)[0] == ["15", "5", "0"]
    background = page.run(style_of(".team.local .name", "backgroundColor"))
    assert background == "rgb(0, 255, 0)"
    assert page.run("window.notReloaded") is True


def test_draws_as_many_sets_as_the_file_has(open_overlay: OpenOverlay) -> None:
    page = open_overlay(make_state())

    for count in (1, 5, 3):
        sets = list(range(count))
        page.write(
            make_state(
                local={"name": "A", "color": "#E53935", "sets": sets},
                visitor={"name": "B", "color": "#1E88E5", "sets": sets},
                current_set=1,
            )
        )
        page.wait_for(SCORES, [[str(points) for points in sets]] * 2)
        assert page.run("document.querySelectorAll('.header .set').length") == count


def test_a_name_with_html_is_shown_as_text(open_overlay: OpenOverlay) -> None:
    name = "<img src=x onerror='window.hacked=true'><b>A</b>"
    page = open_overlay(
        make_state(local={"name": name, "color": "#E53935", "sets": [0, 0, 0]})
    )
    page.wait_for_updates()

    assert page.run(NAMES)[0] == name
    assert page.run("document.querySelectorAll('.name *').length") == 0
    assert page.run("window.hacked === undefined") is True


# Current set


def test_only_the_current_set_is_highlighted(open_overlay: OpenOverlay) -> None:
    page = open_overlay(make_state(current_set=2))
    assert page.run(CURRENT) == [[2], [2], [2]]
    looks = page.run(
        "[...document.querySelectorAll('.team.local .score')]"
        ".map(e => getComputedStyle(e).backgroundColor)"
    )
    assert looks[0] == looks[2] != looks[1]

    page.write(make_state(current_set=3))

    page.wait_for(CURRENT, [[3], [3], [3]])


def test_a_file_without_current_set_highlights_the_first(
    open_overlay: OpenOverlay,
) -> None:
    state = make_state()
    del state["current_set"]

    assert open_overlay(state).run(CURRENT) == [[1], [1], [1]]


# Design


def test_changing_the_style_loads_its_design(open_overlay: OpenOverlay) -> None:
    page = open_overlay(make_state())
    (page.folder / "styles" / "other.css").write_text(":root { --test: other; }")
    page.run("window.notReloaded = true")

    page.write(make_state(style="other"))
    page.wait_for(ACCENT, "other")

    page.write(make_state(style="classic"))
    page.wait_for(ACCENT, "")
    assert page.run("window.notReloaded") is True


@pytest.mark.parametrize("style", ["missing", "../secret", "base", "", None])
def test_an_unknown_style_uses_the_default_design(
    open_overlay: OpenOverlay, style: str | None
) -> None:
    page = open_overlay(make_state(style="classic"))
    expected = page.run(style_of(".team.local .name", "backgroundColor"))
    (page.folder / "secret.css").write_text(":root { --test: secret; }")

    page.write(make_state(style=style, current_set=1))
    page.wait_for(CURRENT, [[1], [1], [1]])
    page.wait_for_updates()

    assert page.run(ACCENT) == ""
    assert page.run(style_of(".team.local .name", "backgroundColor")) == expected
    sheets = "[...document.styleSheets].map(s => s.href.split('/').pop())"
    assert "classic.css" in page.run(sheets)


# Appearance of every design


def test_the_expected_designs_exist() -> None:
    assert {"classic", "compact", "tv", "fronton"} <= set(DESIGNS)


@pytest.mark.parametrize("design", DESIGNS)
@pytest.mark.parametrize("name", ["A", "Club de Pelota San Fermín de Iruña " * 3])
@pytest.mark.parametrize("sets", [[15, 15, 10], [15, 15, 10, 15, 15]])
def test_everything_fits_in_the_recommended_size(
    open_overlay: OpenOverlay, design: str, name: str, sets: list[int]
) -> None:
    team = {"name": name, "color": "#E53935", "sets": sets}
    page = open_overlay(
        make_state(local=team, visitor=team, style=design, current_set=len(sets))
    )

    assert page.run("[innerWidth, innerHeight]") == [800, 200]
    outside = page.run(
        "[...document.querySelectorAll('#scoreboard, .name, .set, .score')]"
        ".filter(e => { const r = e.getBoundingClientRect(); return"
        " r.left < 0 || r.top < 0 || r.right > innerWidth || r.bottom > innerHeight })"
        ".map(e => e.className)"
    )
    assert outside == []
    cut_scores = page.run(
        "[...document.querySelectorAll('.score')]"
        ".filter(e => e.scrollWidth > e.clientWidth).length"
    )
    assert cut_scores == 0
    for side in ("local", "visitor"):
        label = f"document.querySelector('.team.{side} .name')"
        is_cut = page.run(f"{label}.scrollWidth > {label}.clientWidth")
        assert is_cut is (len(name) > 1)
        assert page.run(style_of(f".team.{side} .name", "textOverflow")) == "ellipsis"


@pytest.mark.parametrize("design", DESIGNS)
def test_an_ordinary_name_is_complete_in_the_last_set(
    open_overlay: OpenOverlay, design: str
) -> None:
    team = {"name": "Team 2", "color": "#E53935", "sets": [15, 15, 10]}
    page = open_overlay(
        make_state(local=team, visitor=team, style=design, current_set=3)
    )
    page.wait_for("[...document.fonts].map(f => [f.family, f.status])", INTER_LOADED)

    cut_names = page.run(
        "[...document.querySelectorAll('.team .name')]"
        ".filter(e => e.scrollWidth > e.clientWidth).length"
    )
    assert cut_names == 0


@pytest.mark.parametrize("design", DESIGNS)
def test_names_and_current_points_are_visible(
    open_overlay: OpenOverlay, design: str
) -> None:
    page = open_overlay(make_state(style=design))

    for selector in (".team .name", ".team .score.current"):
        sizes = page.run(
            f"[...document.querySelectorAll('{selector}')].map(e =>"
            " { const r = e.getBoundingClientRect(); return [r.width, r.height] })"
        )
        assert len(sizes) == 2
        assert all(width >= 30 and height >= 20 for width, height in sizes)


# Color behind an element: its background and those of its parents, over a page
# that may show anything.
BEHIND = """(selector, page) => {
  const layers = [];
  for (let e = document.querySelector(selector); e; e = e.parentElement) {
    const [r, g, b, a = 1] =
      getComputedStyle(e).backgroundColor.match(/[\\d.]+/g).map(Number);
    layers.unshift([[r, g, b], a]);
  }
  return layers.reduce((below, [color, alpha]) =>
    below.map((c, i) => Math.round(color[i] * alpha + c * (1 - alpha))), page);
}"""


@pytest.mark.parametrize("design", DESIGNS)
@pytest.mark.parametrize("color", ["#000000", "#112233", "#959595", "#FFEE00"])
def test_text_is_readable_on_any_team_color(
    open_overlay: OpenOverlay, design: str, color: str
) -> None:
    team = {"name": "A", "color": color, "sets": [15, 4, 0]}
    page = open_overlay(make_state(local=team, style=design))

    for selector in (".team.local .name", ".team.local .score.current"):
        text = rgb(page.run(style_of(selector, "color")))
        for behind_page in ([0, 0, 0], [255, 255, 255]):
            background = page.run(f"({BEHIND})({selector!r}, {behind_page})")
            assert contrast(text, background) >= 3


@pytest.mark.parametrize("design", DESIGNS)
def test_the_page_is_transparent(open_overlay: OpenOverlay, design: str) -> None:
    page = open_overlay(make_state(style=design))

    for element in ("html", "body"):
        color = page.run(style_of(element, "backgroundColor"))
        assert color == "rgba(0, 0, 0, 0)"


def test_the_font_is_loaded_from_the_project(open_overlay: OpenOverlay) -> None:
    page = open_overlay(make_state())

    page.wait_for("[...document.fonts].map(f => [f.family, f.status])", INTER_LOADED)
    origins = page.run(
        "performance.getEntriesByType('resource')"
        ".every(entry => entry.name.startsWith(location.origin))"
    )
    assert origins is True


# Failures


WRONG_COLOR = json.dumps(
    make_state(local={"name": "A", "color": None, "sets": [1, 0, 0]})
)


@pytest.mark.parametrize("content", ['{"local": ', "null", "{}", WRONG_COLOR, None])
def test_keeps_the_last_state_until_the_file_is_valid_again(
    open_overlay: OpenOverlay, content: str | None
) -> None:
    page = open_overlay(make_state())

    if content is None:
        (page.folder / "scoreboard_state.json").unlink()
    else:
        page.write_text(content)
    page.wait_for_updates()
    assert page.run(NAMES) == ["Iruña", "Peña Ágora"]
    assert page.run(SCORES) == [["15", "4", "0"], ["9", "7", "0"]]

    page.write(
        make_state(local={"name": "Team 1", "color": "#E53935", "sets": [1, 0, 0]})
    )
    page.wait_for(NAMES, ["Team 1", "Peña Ágora"])


def test_only_the_points_that_change_are_animated(open_overlay: OpenOverlay) -> None:
    page = open_overlay(make_state())
    page.wait_for_updates()
    assert page.run("window.animated") == []

    page.write(
        make_state(local={"name": "Iruña", "color": "#E53935", "sets": [15, 5, 0]})
    )
    page.wait_for("window.animated", ["5"])
    page.wait_for_updates()
    page.write(
        make_state(local={"name": "Iruña", "color": "#E53935", "sets": [15, 6, 0]})
    )
    page.wait_for("window.animated", ["5", "6"])


def test_changing_the_design_does_not_animate_old_points(
    open_overlay: OpenOverlay,
) -> None:
    page = open_overlay(make_state())
    changed = {"name": "Iruña", "color": "#E53935", "sets": [15, 5, 0]}
    (page.folder / "styles" / "other.css").write_text(
        ":root { --test: other; }"
        " .score-updated { animation: other 0.1s; }"
        " @keyframes other { 50% { opacity: 0; } }"
    )
    page.write(make_state(local=changed))
    page.wait_for("window.animated", ["5"])
    page.wait_for_updates()

    page.write(make_state(local=changed, style="other"))
    page.wait_for(ACCENT, "other")
    page.wait_for_updates()

    assert page.run("window.animated") == ["5"]


@pytest.mark.parametrize("design", DESIGNS)
def test_a_new_match_does_not_animate_the_next_set(
    open_overlay: OpenOverlay, design: str
) -> None:
    page = open_overlay(make_state(style=design))
    empty = {
        "local": {"name": "Iruña", "color": "#E53935", "sets": [0, 0, 0]},
        "visitor": {"name": "Peña Ágora", "color": "#1E88E5", "sets": [0, 0, 0]},
    }
    page.write(make_state(**empty, style=design, current_set=1))
    page.wait_for(CURRENT, [[1], [1], [1]])
    page.wait_for_updates()
    before = page.run("window.animated")

    page.write(make_state(**empty, style=design, current_set=2))
    page.wait_for(CURRENT, [[2], [2], [2]])
    page.wait_for_updates()

    assert page.run("window.animated") == before


@pytest.mark.parametrize("design", DESIGNS)
def test_a_point_hidden_while_animated_is_not_animated_again(
    open_overlay: OpenOverlay, design: str
) -> None:
    page = open_overlay(make_state(style=design))
    scored = {"name": "Iruña", "color": "#E53935", "sets": [15, 5, 0]}

    def render(current_set: int) -> None:
        state = make_state(local=scored, style=design, current_set=current_set)
        page.run(f"render({json.dumps(state)}, true)")

    render(2)
    page.wait_for("window.animated", ["5"])
    render(1)  # Before the animation ends: the state file is too slow for this.
    page.wait_for_updates()
    render(2)
    page.wait_for_updates()

    assert page.run("window.animated") == ["5"]


def test_a_point_that_arrives_with_a_new_design_is_not_animated(
    open_overlay: OpenOverlay,
) -> None:
    page = open_overlay(make_state())
    scored = {"name": "Iruña", "color": "#E53935", "sets": [15, 5, 0]}

    page.write(make_state(local=scored, style="tv"))
    page.wait_for(SCORES, [["15", "5", "0"], ["9", "7", "0"]])
    page.wait_for_updates()

    assert page.run("window.animated") == []


# Preview page


def test_the_preview_shows_every_design(page: Any) -> None:
    page.open("preview.html")
    shown = (
        "[...document.querySelectorAll('iframe')].map(frame => ["
        " new URL(frame.src).searchParams.get('preview'),"
        " frame.contentDocument.querySelectorAll('link.design').length,"
        " frame.contentDocument.querySelectorAll('.team .score').length]).sort()"
    )

    page.wait_for(shown, [[design, 1, 6] for design in DESIGNS])
