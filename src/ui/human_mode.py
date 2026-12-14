"""Human mode (Phase 7): the player types digits, the rules explain mistakes.

No pygame in this file, so it is fully unit-tested (tests/test_human_mode.py).

Coordinates are ``(row, column)`` counted from 0, the same numbers the board
view prints on its axes and the same numbers the AI messages use
("Cell (3,5) chosen ..."). Boxes are numbered 0..N-1 in reading order and also
get a name ("the top-right box") because players cannot see box numbers.

Two kinds of wrong digit:

* A digit that breaks a rule (same digit already in the row, column or box) is
  REFUSED, and the message names the broken row / column / box.
* A digit that is legal but leads to a dead end is accepted (the rules allow
  it). The solver's answer is used to tell the player: the Hint button points
  at it, and if the board already has a cell with no legal digit it is shown
  exactly like the AI's dead end (red cell, outlined culprits).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

from src.core.cell_strategy import mrv
from src.core.state import (
    Board,
    Cell,
    box_cells,
    box_index,
    box_size,
    col_cells,
    empty_cells,
    is_dead_end,
    is_goal,
    legal_digits,
    make_board,
    row_cells,
    size,
)
from src.search.search_core import find_culprits

# kinds drive the color of the message
OK, ERROR, WARNING, HINT, WIN, INFO = "ok", "error", "warning", "hint", "win", "info"


@dataclass(frozen=True)
class MoveResult:
    ok: bool
    message: str
    kind: str = INFO
    cells: Tuple[Cell, ...] = ()       # cells to outline in red
    region: Tuple[Cell, ...] = ()      # cells to tint (the broken row/column/box)
    dead: Optional[Cell] = None        # empty cell with no legal digit
    hint_cell: Optional[Cell] = None


def box_name(index: int, n: int) -> str:
    """'top-left', 'center', ... for the box with this index."""
    b = box_size(n)
    br, bc = divmod(index, b)
    rows = ["top", "bottom"] if b == 2 else ["top", "middle", "bottom"]
    cols = ["left", "right"] if b == 2 else ["left", "middle", "right"]
    if b == 3 and br == 1 and bc == 1:
        return "center"
    return f"{rows[br]}-{cols[bc]}"


def find_conflicts(board: Board, cell: Cell, digit: int) -> Dict[str, List[Cell]]:
    """Cells that already hold ``digit`` in the row / column / box of ``cell``.

    The cell itself is ignored, so overwriting a digit is judged fairly.
    Returns only the groups that have a conflict: keys 'row', 'column', 'box'.
    """
    n = size(board)
    r, c = cell
    groups = {"row": row_cells(r, n), "column": col_cells(c, n), "box": box_cells(r, c, n)}
    found: Dict[str, List[Cell]] = {}
    for name, cells in groups.items():
        same = [(pr, pc) for pr, pc in cells if (pr, pc) != cell and board[pr][pc] == digit]
        if same:
            found[name] = same
    return found


def explain_conflict(board: Board, cell: Cell, digit: int) -> MoveResult:
    """The refusal message for a digit that breaks the rules."""
    n = size(board)
    r, c = cell
    found = find_conflicts(board, cell, digit)
    names = {
        "row": f"row {r}",
        "column": f"column {c}",
        "box": f"the {box_name(box_index(r, c, n), n)} box",
    }
    parts = [names[k] for k in ("row", "column", "box") if k in found]
    where = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    culprits = tuple(dict.fromkeys(x for k in found for x in found[k]))
    region: List[Cell] = []
    n_cells = {"row": row_cells(r, n), "column": col_cells(c, n), "box": box_cells(r, c, n)}
    for k in found:
        region.extend(n_cells[k])
    return MoveResult(
        False,
        f"Can't put {digit} in cell ({r},{c}): {digit} is already in {where}.",
        ERROR, cells=culprits, region=tuple(dict.fromkeys(region)))


class HumanGame:
    """The player's board. Givens are fixed; everything else can be edited."""

    def __init__(self, puzzle: Sequence[Sequence[int]],
                 solution: Optional[Board] = None) -> None:
        self.puzzle: Board = make_board(puzzle)
        self.n = size(self.puzzle)
        self.givens = frozenset(
            (r, c) for r, row in enumerate(self.puzzle) for c, v in enumerate(row) if v)
        self.solution: Optional[Board] = solution
        self.solution_known = solution is not None
        self.board: Board = self.puzzle
        self.selected: Optional[Cell] = None
        self.hints_used = 0
        self.rejected = 0                # digits refused by the rules
        self.flagged: frozenset = frozenset()
        self.last: Optional[MoveResult] = None

    # -- helpers ---------------------------------------------------------
    def set_solution(self, solution: Optional[Board]) -> None:
        """Called when the solver finishes (None = it proved no solution)."""
        self.solution = solution
        self.solution_known = True

    def reset(self) -> None:
        self.board = self.puzzle
        self.selected = None
        self.hints_used = 0
        self.rejected = 0
        self.flagged = frozenset()
        self.last = None

    @property
    def filled(self) -> int:
        return sum(1 for row in self.board for v in row if v)

    @property
    def total_cells(self) -> int:
        return self.n * self.n

    @property
    def is_solved(self) -> bool:
        return is_goal(self.board)

    def _set(self, cell: Cell, digit: int) -> None:
        r, c = cell
        row = self.board[r][:c] + (digit,) + self.board[r][c + 1:]
        self.board = self.board[:r] + (row,) + self.board[r + 1:]

    def _done(self, result: MoveResult) -> MoveResult:
        self.last = result
        return result

    # -- selection -------------------------------------------------------
    def select(self, cell: Optional[Cell]) -> None:
        if cell is not None and not (0 <= cell[0] < self.n and 0 <= cell[1] < self.n):
            cell = None
        self.selected = cell
        self.last = None

    def move_selection(self, dr: int, dc: int) -> None:
        r, c = self.selected if self.selected else (0, 0)
        if self.selected:
            r = (r + dr) % self.n
            c = (c + dc) % self.n
        self.select((r, c))

    # -- moves -----------------------------------------------------------
    def place(self, digit: int, cell: Optional[Cell] = None) -> MoveResult:
        cell = cell or self.selected
        if cell is None:
            return self._done(MoveResult(False, "Click a cell first, then type a digit.", INFO))
        r, c = cell
        if cell in self.givens:
            return self._done(MoveResult(
                False, f"Cell ({r},{c}) is a given clue and cannot be changed.", ERROR,
                cells=(cell,)))
        if not 1 <= digit <= self.n:
            return self._done(MoveResult(False, f"Use digits 1 to {self.n}.", ERROR))
        if find_conflicts(self.board, cell, digit):
            self.rejected += 1
            return self._done(explain_conflict(self.board, cell, digit))

        self._set(cell, digit)
        self.flagged = self.flagged - {cell}
        if self.is_solved:
            extra = f" ({self.hints_used} hint{'s' if self.hints_used != 1 else ''} used)" \
                if self.hints_used else ""
            return self._done(MoveResult(True, f"You solved it!{extra}", WIN))
        if is_dead_end(self.board):
            dead = mrv(self.board).cell          # first cell with no legal digit
            culprits = tuple(find_culprits(self.board, dead))
            return self._done(MoveResult(
                True,
                f"Allowed by the rules, but cell ({dead[0]},{dead[1]}) now has no legal "
                f"digit: one of the digits you placed must be wrong.",
                WARNING, cells=culprits, dead=dead))
        return self._done(MoveResult(True, f"Placed {digit} in cell ({r},{c}).", OK))

    def clear(self, cell: Optional[Cell] = None) -> MoveResult:
        cell = cell or self.selected
        if cell is None:
            return self._done(MoveResult(False, "Click a cell first.", INFO))
        r, c = cell
        if cell in self.givens:
            return self._done(MoveResult(
                False, f"Cell ({r},{c}) is a given clue and cannot be changed.", ERROR,
                cells=(cell,)))
        if self.board[r][c]:
            self._set(cell, 0)
            self.flagged = self.flagged - {cell}
        return self._done(MoveResult(True, f"Cleared cell ({r},{c}).", OK))

    def hint(self) -> MoveResult:
        """Ask the solver for the next safe move and play it."""
        if self.is_solved:
            return self._done(MoveResult(False, "The puzzle is already solved.", INFO))
        if not self.solution_known:
            return self._done(MoveResult(False, "The solver is still thinking; try again in a moment.", INFO))
        if self.solution is None:
            return self._done(MoveResult(False, "The solver found no solution for this puzzle.", ERROR))

        wrong = [(r, c) for r in range(self.n) for c in range(self.n)
                 if (r, c) not in self.givens and self.board[r][c]
                 and self.board[r][c] != self.solution[r][c]]
        if wrong:
            cell = wrong[0]
            self.flagged = frozenset(wrong)
            self.selected = cell
            return self._done(MoveResult(
                False,
                f"Cell ({cell[0]},{cell[1]}): {self.board[cell[0]][cell[1]]} breaks no rule, "
                f"but the puzzle cannot be finished with it. Clear it (Backspace).",
                WARNING, cells=tuple(wrong)))

        choice = mrv(self.board)
        cell = choice.cell
        digit = self.solution[cell[0]][cell[1]]
        k = len(choice.candidates)
        self._set(cell, digit)
        self.hints_used += 1
        self.selected = cell
        word = "candidate" if k == 1 else "candidates"
        text = (f"Hint: cell ({cell[0]},{cell[1]}) has {k} {word} {list(choice.candidates)}; "
                f"the solver puts {digit} here.")
        if self.is_solved:
            text += " Puzzle solved!"
        return self._done(MoveResult(True, text, WIN if self.is_solved else HINT,
                                     hint_cell=cell))

    def pencil_marks(self) -> Dict[Cell, Tuple[int, ...]]:
        return {cell: legal_digits(self.board, *cell) for cell in empty_cells(self.board)}
