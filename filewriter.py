import copy
import json
import logging
import os
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_STATE: dict[str, Any] = {
    "local": {"name": "LOCAL", "color": "#E53935", "sets": [0, 0, 0]},
    "visitor": {"name": "VISITOR", "color": "#1E88E5", "sets": [0, 0, 0]},
    "style": "modern",
}

_HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
_REPLACE_ATTEMPTS = 5
_REPLACE_RETRY_SECONDS = 0.02


def _valid_text(value: object, default: str) -> str:
    """Return the value if it is a non-empty string, or the default."""
    return value if isinstance(value, str) and value else default


def _valid_color(value: object, default: str) -> str:
    """Return the value if it is a #RRGGBB color, or the default."""
    if isinstance(value, str) and _HEX_COLOR.fullmatch(value):
        return value
    return default


def _valid_sets(value: object, default: list[int]) -> list[int]:
    """Return one score per set, using the default for each invalid one."""
    scores = value if isinstance(value, list) else []
    return [
        # type() and not isinstance(): True and False are also int.
        scores[i] if i < len(scores) and type(scores[i]) is int and scores[i] >= 0
        else fallback
        for i, fallback in enumerate(default)
    ]


def _valid_team(value: object, default: dict[str, Any]) -> dict[str, Any]:
    """Return a complete team, using the default for each invalid field."""
    team = value if isinstance(value, dict) else {}
    return {
        "name": _valid_text(team.get("name"), default["name"]),
        "color": _valid_color(team.get("color"), default["color"]),
        "sets": _valid_sets(team.get("sets"), default["sets"]),
    }


def _valid_state(value: object) -> dict[str, Any]:
    """Return a complete state, using the default for each invalid field."""
    state = value if isinstance(value, dict) else {}
    return {
        "local": _valid_team(state.get("local"), DEFAULT_STATE["local"]),
        "visitor": _valid_team(state.get("visitor"), DEFAULT_STATE["visitor"]),
        "style": _valid_text(state.get("style"), DEFAULT_STATE["style"]),
    }


class FileWriter:
    """Manages scoreboard state persistence.
    
    This class handles reading and writing the scoreboard state to a JSON file.
    The state is read by the HTML overlay to update OBS in real-time.
    """
    
    def __init__(
        self,
        info_path: str | Path,
        on_save: Callable[[bool], None] | None = None,
    ) -> None:
        """Initialize FileWriter with root path.
        
        Args:
            info_path: Folder where scoreboard_state.json is located
            on_save: Called after each save with True if it worked, False if not
        """
        self._rootpath = Path(info_path)
        self._state_file = self._rootpath / "scoreboard_state.json"
        self._on_save = on_save
        self._state = self._load_state()
    
    def _load_state(self) -> dict[str, Any]:
        """Load state from JSON file, completing missing or invalid values.
        
        Returns:
            Current scoreboard state
        """
        data: object = None
        try:
            # utf-8-sig also accepts the BOM that some Windows editors add.
            data = json.loads(self._state_file.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            logger.info("No saved state in %s, using defaults", self._state_file)
        except (OSError, ValueError):
            # ValueError covers both invalid JSON and invalid UTF-8.
            logger.exception("Could not load state from %s", self._state_file)
        return _valid_state(data)
    
    def _save_state(self) -> None:
        """Save current state to JSON file and report the result."""
        try:
            self._write_state_file()
        except OSError:
            logger.exception("Could not save state to %s", self._state_file)
            saved = False
        else:
            saved = True
        if self._on_save:
            self._on_save(saved)
    
    def _write_state_file(self) -> None:
        """Replace the state file in one step, so no reader sees half of it."""
        self._state_file.parent.mkdir(parents=True, exist_ok=True)
        temp_file = self._state_file.with_suffix(".json.tmp")
        try:
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(self._state, f, indent=2)
            self._replace_state_file(temp_file)
        except OSError:
            temp_file.unlink(missing_ok=True)
            raise
    
    def _replace_state_file(self, temp_file: Path) -> None:
        """Move the temporary file over the state file.
        
        Windows refuses to replace a file while another program is reading it,
        and the overlay reads this one twice per second, so retry briefly.
        """
        for attempt in range(1, _REPLACE_ATTEMPTS + 1):
            try:
                os.replace(temp_file, self._state_file)
                return
            except PermissionError:
                if attempt == _REPLACE_ATTEMPTS:
                    raise
                time.sleep(_REPLACE_RETRY_SECONDS)
    
    def change_set(self, set_number: int) -> None:
        """Change the current set number.
        
        Args:
            set_number (int): Set number (1-3)
        """
        # This method is now managed by the set score methods
        # Sets are now part of the sets array
        pass
    
    def set_local_set_score(self, set_number: int, points: int) -> None:
        """Update local team score for a specific set.
        
        Args:
            set_number (int): Set number (1-3, 0-indexed to 0-2 in array)
            points (int): New points value
        """
        if 1 <= set_number <= 3:
            self._state["local"]["sets"][set_number - 1] = points
            self._save_state()
    
    def set_visitor_set_score(self, set_number: int, points: int) -> None:
        """Update visitor team score for a specific set.
        
        Args:
            set_number (int): Set number (1-3, 0-indexed to 0-2 in array)
            points (int): New points value
        """
        if 1 <= set_number <= 3:
            self._state["visitor"]["sets"][set_number - 1] = points
            self._save_state()
    
    def set_local_value(self, set_number: int, points: int) -> None:
        """Update local team points (deprecated - use set_local_set_score).
        
        Args:
            set_number (int): Set number (1-3)
            points (int): New points value
        """
        # Backwards compatibility: sets the first set
        self.set_local_set_score(set_number, points)
    
    def set_visiting_value(self, set_number: int, points: int) -> None:
        """Update visitor team points (deprecated - use set_visitor_set_score).
        
        Args:
            set_number (int): Set number (1-3)
            points (int): New points value
        """
        # Backwards compatibility: sets the first set
        self.set_visitor_set_score(set_number, points)
    
    def set_local_color(self, color: str) -> None:
        """Update local team color.
        
        Args:
            color (str): Hex color code
        """
        self._state["local"]["color"] = color
        self._save_state()
    
    def set_visitor_color(self, color: str) -> None:
        """Update visitor team color.
        
        Args:
            color (str): Hex color code
        """
        self._state["visitor"]["color"] = color
        self._save_state()
    
    def set_style(self, style: str) -> None:
        """Update overlay style.
        
        Args:
            style (str): Style name ('modern' or 'classic')
        """
        self._state["style"] = style
        self._save_state()
    
    def get_state(self) -> dict:
        """Get current state.
        
        Returns:
            dict: Independent copy of the current scoreboard state
        """
        return copy.deepcopy(self._state)
    
    def set_local_name(self, name: str) -> None:
        """Update local team name.
        
        Args:
            name (str): Team name
        """
        if not name:
            name = "LOCAL"
        self._state["local"]["name"] = name
        self._save_state()
    
    def set_visitor_name(self, name: str) -> None:
        """Update visitor team name.
        
        Args:
            name (str): Team name
        """
        if not name:
            name = "VISITOR"
        self._state["visitor"]["name"] = name
        self._save_state()

    def get_local_set_score(self, set_number: int) -> int:
        """Get local team score for a specific set.
        
        Args:
            set_number (int): Set number (1-3)"""
        if 1 <= set_number <= 3:
            return self._state["local"]["sets"][set_number - 1]
        return 0
    
    def get_visitor_set_score(self, set_number: int) -> int:
        """Get visitor team score for a specific set.
        
        Args:
            set_number (int): Set number (1-3)
        """
        if 1 <= set_number <= 3:
            return self._state["visitor"]["sets"][set_number - 1]
        return 0
    
    def reset_scores(self, values="scores") -> None:
        """Reset all scores to zero."""
        for team in ("local", "visitor"):
            if values == "all":
                self._state[team] = copy.deepcopy(DEFAULT_STATE[team])
            else:
                self._state[team]["sets"] = [0, 0, 0]
        self._save_state()
