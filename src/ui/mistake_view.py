"""Mistake view (Phase 7, task 5): how a dead end and its repair are shown.

A mistake, in this project, is a dead end: an empty cell with no legal digit.
The replay events say it all, in this order::

    pick_cell  ->  dead_end  ->  backtrack ... backtrack  ->  place ...  (search resumes)

``phase_at`` reads the events (so it works when the user steps backward or
jumps around) and tells the interface which phase the current frame is in:

    DEAD   the dead cell flashes red, the culprits are outlined
    UNDO   the placements are cleared one by one in orange
    NONE   nothing special

``MistakeView.tick`` also makes the replay *dwell* for about a second on the
dead end when the speed is low, so a viewer has time to read the message.
This file has no pygame code, so it is unit-tested.
"""
from __future__ import annotations

import math
from bisect import bisect_left
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence

from src.viz import colors

NONE, DEAD, UNDO = "none", "dead", "undo"
LOOKBACK = 400          # how far back to look for the dead_end of a backtrack run


class MistakeLog:
    """Positions of every dead_end event, to count mistakes so far in O(log n)."""

    def __init__(self, events: Sequence[Dict[str, Any]]) -> None:
        self.dead_indices: List[int] = [
            i for i, e in enumerate(events) if e["type"] == "dead_end"]

    @property
    def total(self) -> int:
        return len(self.dead_indices)

    def count_through(self, index: int) -> int:
        """Dead ends among the first ``index`` events (events applied so far)."""
        return bisect_left(self.dead_indices, index)


def phase_at(events: Sequence[Dict[str, Any]], index: int) -> str:
    """Mistake phase after ``index`` events have been applied."""
    i = index - 1
    if i < 0 or i >= len(events):
        return NONE
    kind = events[i]["type"]
    if kind == "dead_end":
        return DEAD
    if kind == "backtrack":
        j = i
        while j >= 0 and i - j < LOOKBACK and events[j]["type"] == "backtrack":
            j -= 1
        if j >= 0 and events[j]["type"] == "dead_end":
            return UNDO
    return NONE


@dataclass(frozen=True)
class Banner:
    text: str
    color: tuple


class MistakeView:
    DWELL_SECONDS = 1.0         # pause on a dead end ...
    DWELL_MAX_SPEED = 40.0      # ... unless the speed is above this (events/s)
    FLASH_HZ = 2.5

    def __init__(self) -> None:
        self._hold = 0.0

    def reset(self) -> None:
        self._hold = 0.0

    # -- what to show ----------------------------------------------------
    def banner(self, replay) -> Optional[Banner]:
        """Header banner for the current frame, or None."""
        if replay is None:
            return None
        phase = phase_at(replay.events, replay.index)
        if phase == DEAD:
            r, c = replay.state.dead
            return Banner(f"Mistake: cell ({r},{c}) has no legal digit", colors.RED)
        if phase == UNDO:
            return Banner("Correcting the mistake: undoing placements", colors.ORANGE)
        return None

    def flash(self, now: float) -> float:
        """0..1 pulse used to make the dead cell blink."""
        return 0.5 + 0.5 * math.sin(2 * math.pi * self.FLASH_HZ * now)

    # -- pacing ----------------------------------------------------------
    def tick(self, replay, dt: float):
        """Like ``replay.tick(dt)`` but lingers on dead ends at low speed."""
        if not replay.playing:
            return replay.state
        if self._hold > 0:
            self._hold -= dt
            return replay.state
        before = replay.index
        state = replay.tick(dt)
        if (replay.index != before and replay.speed <= self.DWELL_MAX_SPEED
                and phase_at(replay.events, replay.index) == DEAD):
            self._hold = self.DWELL_SECONDS
        return state
