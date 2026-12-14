"""Replay controller (Phase 6).

Turns the list of events produced by any ``solve(...)`` into frames the
interface can draw: play, pause, step forward, step back, jump, speed.

How events change the picture (matches ``search_core.py``):

    pick_cell   the strategy chose a cell            -> yellow outline
    try         a child was generated (digit tried)  -> blue (board unchanged)
    place       the displayed board moves onto it    -> digit written (green)
    dead_end    cell with no legal digit             -> red + culprits outlined
    backtrack   a placement is undone                -> digit erased (orange)
    goal        solved                               -> ``solved = True``

The state at event ``i`` is always rebuilt from the initial board (with a
checkpoint every ``CHECKPOINT_EVERY`` events), so stepping back returns the
exact board you had before.

This file imports only ``src.core.state`` (a lower layer). It never imports
search code or the interface, and it never modifies events or the puzzle.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.core.state import Board, legal_digits, make_board
from src.viz import colors

Cell = Tuple[int, int]
Event = Dict[str, Any]

CHECKPOINT_EVERY = 64


@dataclass(frozen=True)
class ReplayState:
    """Everything the interface needs to draw one frame."""
    index: int                          # events applied so far (0 = start)
    board: Board
    chosen: Optional[Cell] = None       # cell from the last pick_cell
    trying: Optional[Tuple[Cell, int]] = None   # (cell, digit) of last try
    dead: Optional[Cell] = None
    culprits: Tuple[Cell, ...] = ()
    backtracking: Optional[Cell] = None
    solved: bool = False
    message: str = ""
    frontier_size: int = 0
    nodes_expanded: int = 0
    depth: int = 0                      # digits placed on top of the clues
    g: Optional[float] = None
    h: Optional[float] = None


def _cell(value) -> Cell:
    return (int(value[0]), int(value[1]))


def _set(board: Board, cell: Cell, digit: int) -> Board:
    r, c = cell
    row = board[r][:c] + (digit,) + board[r][c + 1:]
    return board[:r] + (row,) + board[r + 1:]


def pick_message(cell: Cell, candidates: Sequence[int]) -> str:
    """One sentence for a pick_cell event, e.g. the example in the guide."""
    k = len(candidates)
    where = f"Cell ({cell[0]},{cell[1]}) chosen"
    if k == 0:
        return f"{where}: no candidates {list(candidates)}"
    word = "candidate" if k == 1 else "candidates"
    only = "only " if k <= 2 else ""
    return f"{where}: {only}{k} {word} {list(candidates)}"


def apply_event(state: ReplayState, event: Event) -> ReplayState:
    """State after one event. Pure: neither argument is modified."""
    t = event["type"]
    fields = dict(
        index=state.index + 1,
        board=state.board,
        chosen=state.chosen,
        trying=None,
        dead=None,
        culprits=(),
        backtracking=None,
        solved=state.solved,
        message="",
        frontier_size=event.get("frontier_size", 0),
        nodes_expanded=event.get("nodes_expanded", 0),
        depth=state.depth,
        g=event.get("g"),
        h=event.get("h"),
    )
    if t == "pick_cell":
        cell = _cell(event["cell"])
        fields["chosen"] = cell
        fields["message"] = pick_message(cell, list(event["candidates"]))
    elif t == "try":
        cell = _cell(event["cell"])
        fields["trying"] = (cell, event["digit"])
        fields["message"] = f"Trying {event['digit']} in cell ({cell[0]},{cell[1]})"
    elif t == "place":
        cell = _cell(event["cell"])
        fields["board"] = _set(state.board, cell, event["digit"])
        fields["depth"] = event.get("depth", state.depth + 1)
        fields["chosen"] = None
        fields["message"] = f"Placed {event['digit']} in cell ({cell[0]},{cell[1]})"
    elif t == "dead_end":
        fields["dead"] = _cell(event["cell"])
        fields["culprits"] = tuple(_cell(x) for x in event["culprits"])
        reason = str(event["reason"])
        fields["chosen"] = None
        fields["message"] = (reason[:1].upper() + reason[1:]
                            + "; undoing the last placement")
    elif t == "backtrack":
        cell = _cell(event["cell"])
        fields["board"] = _set(state.board, cell, 0)
        fields["backtracking"] = cell
        fields["depth"] = event.get("to_depth", max(0, state.depth - 1))
        fields["chosen"] = None
        fields["message"] = (f"Backtrack: clearing {event['digit']} from "
                            f"cell ({cell[0]},{cell[1]})")
    elif t == "goal":
        fields["solved"] = True
        fields["chosen"] = None
        fields["message"] = "Solved!"
    else:
        raise ValueError(f"unknown event type: {t!r}")
    return ReplayState(**fields)


class Replay:
    """Controller. The interface calls these methods and reads ``.state``."""

    SPEED_MIN, SPEED_MAX = 0.1, 1000.0      # events per second

    def __init__(self, initial_board: Sequence[Sequence[int]],
                events: Sequence[Event], speed: float = 5.0):
        self.initial: Board = make_board(initial_board)
        self.events: List[Event] = list(events)
        self.givens = frozenset(
            (r, c) for r, row in enumerate(self.initial)
            for c, v in enumerate(row) if v)
        self.playing = False
        self.speed = 5.0
        self.set_speed(speed)
        self._acc = 0.0
        self._index = 0
        self._checkpoints: Dict[int, ReplayState] = {
            0: ReplayState(0, self.initial)}

    # -- position ----------------------------------------------------------
    @property
    def index(self) -> int:
        return self._index

    @property
    def total(self) -> int:
        return len(self.events)

    @property
    def at_start(self) -> bool:
        return self._index == 0

    @property
    def at_end(self) -> bool:
        return self._index >= self.total

    @property
    def state(self) -> ReplayState:
        return self.state_at(self._index)

    def state_at(self, index: int) -> ReplayState:
        index = max(0, min(self.total, index))
        start = max(i for i in self._checkpoints if i <= index)
        s = self._checkpoints[start]
        for i in range(start, index):
            s = apply_event(s, self.events[i])
            if s.index % CHECKPOINT_EVERY == 0:
                self._checkpoints[s.index] = s
        return s

    # -- controls ----------------------------------------------------------
    def step_forward(self) -> ReplayState:
        if self._index < self.total:
            self._index += 1
        else:
            self.playing = False
        return self.state

    def step_back(self) -> ReplayState:
        if self._index > 0:
            self._index -= 1
        return self.state

    def jump(self, index: int) -> ReplayState:
        self._index = max(0, min(self.total, index))
        return self.state

    def reset(self) -> ReplayState:
        self.playing = False
        self._acc = 0.0
        return self.jump(0)

    def play(self) -> None:
        if self.at_end:
            self.jump(0)
        self.playing = True

    def pause(self) -> None:
        self.playing = False

    def toggle(self) -> None:
        self.pause() if self.playing else self.play()

    def set_speed(self, events_per_second: float) -> None:
        self.speed = max(self.SPEED_MIN, min(self.SPEED_MAX, float(events_per_second)))

    def tick(self, dt_seconds: float) -> ReplayState:
        """Call once per frame; moves forward according to the speed."""
        if self.playing:
            self._acc += dt_seconds * self.speed
            steps = int(self._acc)
            self._acc -= steps
            self._index = min(self.total, self._index + steps)
            if self.at_end:
                self.playing = False
                self._acc = 0.0
        return self.state

    # -- drawing helpers ---------------------------------------------------
    def cell_status(self, cell: Cell, state: Optional[ReplayState] = None) -> str:
        """One status per cell, resolved with ``colors.PRIORITY``."""
        s = state or self.state
        r, c = cell
        found = set()
        if s.dead == cell:
            found.add(colors.DEAD)
        if s.backtracking == cell:
            found.add(colors.BACKTRACK)
        if s.trying and s.trying[0] == cell:
            found.add(colors.TRYING)
        if cell in s.culprits:
            found.add(colors.CULPRIT)
        if s.chosen == cell:
            found.add(colors.CHOSEN)
        if s.board[r][c]:
            found.add(colors.GIVEN if cell in self.givens else colors.PLACED)
        else:
            found.add(colors.EMPTY)
        for status in colors.PRIORITY:
            if status in found:
                return status
        return colors.EMPTY

    def pencil_marks(self, state: Optional[ReplayState] = None) -> Dict[Cell, Tuple[int, ...]]:
        """Candidate overlay: legal digits of every empty cell right now."""
        s = state or self.state
        n = len(s.board)
        return {(r, c): legal_digits(s.board, r, c)
                for r in range(n) for c in range(n) if not s.board[r][c]}


# --- save / load a run ---------------------------------------------------
def save_run(path: str, puzzle: Sequence[Sequence[int]],
            events: Sequence[Event]) -> None:
    """Write the puzzle and its events to a JSON file."""
    payload = {"puzzle": [list(r) for r in puzzle], "events": list(events)}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f)


def load_run(path: str) -> Tuple[Board, List[Event]]:
    """Read a run saved by ``save_run``. Cells come back as tuples."""
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    events: List[Event] = []
    for e in payload["events"]:
        e = dict(e)
        if "cell" in e:
            e["cell"] = _cell(e["cell"])
        if "culprits" in e:
            e["culprits"] = [_cell(x) for x in e["culprits"]]
        events.append(e)
    return make_board(payload["puzzle"]), events
