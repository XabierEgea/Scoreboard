"""Match rules and score, independent of the interface and the state file."""

from collections.abc import Callable, Sequence
from enum import Enum

# Pala: two sets to 15 points and a third one to 10.
PALA_POINTS_PER_SET = (15, 15, 10)


class Team(Enum):
    """The two sides of a match."""

    LOCAL = "local"
    VISITOR = "visitor"


class Match:
    """Holds the score of a match and tells its listeners when it changes.

    Any control (window, remote, keyboard) can change the match, and any
    listener (screen, state file) finds out without knowing where it came from.
    """

    def __init__(self, points_per_set: Sequence[int] = PALA_POINTS_PER_SET) -> None:
        """Start a match in the first set, with no points.

        Args:
            points_per_set: Maximum points of each set, in order.
        """
        self._points_per_set = tuple(points_per_set)
        self._listeners: list[Callable[[], None]] = []
        self._set_index = 0
        self._scores = self._empty_scores()

    @property
    def current_set(self) -> int:
        """Number of the set being played, starting at 1."""
        return self._set_index + 1

    def score(self, team: Team) -> int:
        """Return the points of a team in the current set."""
        return self._scores[team][self._set_index]

    def sets(self, team: Team) -> list[int]:
        """Return a copy of the points of a team in every set."""
        return list(self._scores[team])

    def subscribe(self, listener: Callable[[], None]) -> None:
        """Call the listener, without arguments, after every change."""
        self._listeners.append(listener)

    def add_point(self, team: Team) -> None:
        """Add a point to a team, unless it has the maximum of the set."""
        if self.score(team) < self._points_per_set[self._set_index]:
            self._scores[team][self._set_index] += 1
            self._notify()

    def subtract_point(self, team: Team) -> None:
        """Take a point from a team, unless it has none."""
        if self.score(team) > 0:
            self._scores[team][self._set_index] -= 1
            self._notify()

    def next_set(self) -> None:
        """Move to the next set, unless this is the last one."""
        if self._set_index < len(self._points_per_set) - 1:
            self._set_index += 1
            self._notify()

    def previous_set(self) -> None:
        """Move to the previous set, unless this is the first one."""
        if self._set_index > 0:
            self._set_index -= 1
            self._notify()

    def restore(
        self, current_set: int, local: Sequence[int], visitor: Sequence[int]
    ) -> None:
        """Continue a saved match, limiting the points to each set's maximum.

        Args:
            current_set: Number of the set being played, starting at 1.
            local: Local team points, one value per set.
            visitor: Visitor team points, one value per set.
        """
        self._set_index = current_set - 1
        for team, points in ((Team.LOCAL, local), (Team.VISITOR, visitor)):
            self._scores[team] = [
                min(saved, maximum)
                for saved, maximum in zip(points, self._points_per_set, strict=True)
            ]
        self._notify()

    def reset(self) -> None:
        """Clear every set and go back to the first one.

        Always notifies, so resetting again retries a save that failed.
        """
        self._set_index = 0
        self._scores = self._empty_scores()
        self._notify()

    def _empty_scores(self) -> dict[Team, list[int]]:
        return {team: [0] * len(self._points_per_set) for team in Team}

    def _notify(self) -> None:
        for listener in self._listeners:
            listener()
