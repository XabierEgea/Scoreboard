"""Tests for the match rules."""

from unittest.mock import Mock

import pytest

from match import Match, Team


@pytest.fixture
def match() -> Match:
    return Match()


def add_points(match: Match, team: Team, count: int) -> None:
    for _ in range(count):
        match.add_point(team)


def test_starts_in_the_first_set_with_no_points(match: Match) -> None:
    assert match.current_set == 1
    assert match.sets(Team.LOCAL) == [0, 0, 0]
    assert match.sets(Team.VISITOR) == [0, 0, 0]


@pytest.mark.parametrize(
    ("team", "other"), [(Team.LOCAL, Team.VISITOR), (Team.VISITOR, Team.LOCAL)]
)
def test_points_change_only_one_team_in_the_current_set(
    match: Match, team: Team, other: Team
) -> None:
    match.next_set()
    add_points(match, team, 3)
    match.subtract_point(team)

    assert match.score(team) == 2
    assert match.sets(team) == [0, 2, 0]
    assert match.sets(other) == [0, 0, 0]


def test_score_never_goes_below_zero(match: Match) -> None:
    match.subtract_point(Team.LOCAL)

    assert match.score(Team.LOCAL) == 0


@pytest.mark.parametrize(("set_number", "maximum"), [(1, 15), (2, 15), (3, 10)])
def test_score_stops_at_the_maximum_of_each_set(
    match: Match, set_number: int, maximum: int
) -> None:
    for _ in range(set_number - 1):
        match.next_set()

    add_points(match, Team.LOCAL, maximum + 1)

    assert match.score(Team.LOCAL) == maximum


def test_set_number_stays_within_the_match(match: Match) -> None:
    match.previous_set()
    assert match.current_set == 1

    for _ in range(5):
        match.next_set()
    assert match.current_set == 3


def test_keeps_the_points_of_a_set_when_coming_back(match: Match) -> None:
    add_points(match, Team.LOCAL, 4)
    match.next_set()
    add_points(match, Team.LOCAL, 2)

    match.previous_set()
    assert match.score(Team.LOCAL) == 4

    match.next_set()
    assert match.score(Team.LOCAL) == 2


def test_reset_clears_every_set_and_returns_to_the_first(match: Match) -> None:
    add_points(match, Team.LOCAL, 4)
    match.next_set()
    add_points(match, Team.VISITOR, 2)

    match.reset()

    assert match.current_set == 1
    assert match.sets(Team.LOCAL) == [0, 0, 0]
    assert match.sets(Team.VISITOR) == [0, 0, 0]


def test_returned_sets_are_independent(match: Match) -> None:
    match.sets(Team.LOCAL)[0] = 99

    assert match.sets(Team.LOCAL) == [0, 0, 0]


def test_notifies_every_listener_once_per_change(match: Match) -> None:
    listeners = [Mock(), Mock()]
    for listener in listeners:
        match.subscribe(listener)

    match.add_point(Team.LOCAL)
    match.subtract_point(Team.LOCAL)
    match.next_set()
    match.previous_set()
    match.add_point(Team.VISITOR)
    match.reset()

    assert [listener.call_count for listener in listeners] == [6, 6]


def test_does_not_notify_when_nothing_changes(match: Match) -> None:
    add_points(match, Team.LOCAL, 15)
    listener = Mock()
    match.subscribe(listener)

    match.add_point(Team.LOCAL)
    match.subtract_point(Team.VISITOR)
    match.previous_set()

    listener.assert_not_called()


def test_reset_always_notifies(match: Match) -> None:
    """Resetting again is how the user retries a save that failed."""
    listener = Mock()
    match.subscribe(listener)

    match.reset()
    match.reset()

    assert listener.call_count == 2


def test_restores_a_saved_match(match: Match) -> None:
    match.restore(current_set=2, local=[15, 4, 0], visitor=[9, 7, 0])
    match.add_point(Team.LOCAL)

    assert match.current_set == 2
    assert match.sets(Team.LOCAL) == [15, 5, 0]
    assert match.sets(Team.VISITOR) == [9, 7, 0]


def test_restore_limits_points_to_the_maximum_of_each_set(match: Match) -> None:
    match.restore(current_set=3, local=[99, 15, 12], visitor=[0, 16, 10])

    assert match.sets(Team.LOCAL) == [15, 15, 10]
    assert match.sets(Team.VISITOR) == [0, 15, 10]


def test_restore_notifies_once(match: Match) -> None:
    listener = Mock()
    match.subscribe(listener)

    match.restore(current_set=2, local=[15, 4, 0], visitor=[9, 7, 0])

    listener.assert_called_once_with()
