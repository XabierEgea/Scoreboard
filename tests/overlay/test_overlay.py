"""Tests for the OBS overlay, run in a real browser."""

import json
from collections.abc import Callable
from typing import Any

import pytest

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


def contrast(first: str, second: str) -> float:
    lighter, darker = sorted(
        (luminance(rgb(first)), luminance(rgb(second))), reverse=True
    )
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


@pytest.mark.parametrize("style", ["missing", "../secret", "", None])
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


# Appearance


@pytest.mark.parametrize("name", ["A", "Club de Pelota San Fermín de Iruña " * 3])
@pytest.mark.parametrize("sets", [[15, 15, 10], [15, 15, 10, 15, 15]])
def test_everything_fits_in_the_recommended_size(
    open_overlay: OpenOverlay, name: str, sets: list[int]
) -> None:
    team = {"name": name, "color": "#E53935", "sets": sets}
    page = open_overlay(make_state(local=team, visitor=team))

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
    is_long = len(name) > 1
    label = "document.querySelector('.team.local .name')"
    assert page.run(f"{label}.scrollWidth > {label}.clientWidth") is is_long
    assert page.run(style_of(".team.local .name", "textOverflow")) == "ellipsis"


@pytest.mark.parametrize(
    "color", ["#000000", "#112233", "#808080", "#959595", "#FFEE00", "#FFFFFF"]
)
def test_text_is_readable_on_any_team_color(
    open_overlay: OpenOverlay, color: str
) -> None:
    team = {"name": "A", "color": color, "sets": [15, 4, 0]}
    page = open_overlay(make_state(local=team))

    for selector in (".team.local .name", ".team.local .score.current"):
        text = page.run(style_of(selector, "color"))
        background = page.run(style_of(selector, "backgroundColor"))
        assert contrast(text, background) >= 3


def test_the_page_is_transparent(open_overlay: OpenOverlay) -> None:
    page = open_overlay(make_state())

    for element in ("html", "body"):
        color = page.run(style_of(element, "backgroundColor"))
        assert color == "rgba(0, 0, 0, 0)"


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
