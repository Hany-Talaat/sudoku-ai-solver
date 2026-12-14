"""Cell selection strategies (Phase 3).

A cell strategy answers "which empty cell do we fill next?". It is independent
of the search algorithm, which answers "which partial board do we expand next?".

Every strategy is a function ``strategy(board) -> CellChoice | None``:

* ``None`` means the board has no empty cell (nothing left to choose).
* ``CellChoice.candidates`` is the tuple of legal digits for the chosen cell.
  An empty tuple means the cell is a **dead end** (no legal digit).

Ties are always broken deterministically: the cell that comes first in
row-major order wins.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional, Union

from src.core.state import Board, Cell, empty_cells, legal_digits


@dataclass(frozen=True, slots=True)
class CellChoice:
    """The cell picked by a strategy and its legal digits (increasing order)."""

    cell: Cell
    candidates: tuple[int, ...]

    @property
    def is_dead_end(self) -> bool:
        """True if the chosen cell has no legal digit."""
        return not self.candidates


CellStrategy = Callable[[Board], Optional[CellChoice]]


def first_empty(board: Board) -> Optional[CellChoice]:
    """Pick the first empty cell in row-major order."""
    cells = empty_cells(board)
    if not cells:
        return None
    r, c = cells[0]
    return CellChoice((r, c), legal_digits(board, r, c))


def mrv(board: Board) -> Optional[CellChoice]:
    """Minimum Remaining Values: pick the empty cell with the fewest legal digits.

    Ties go to the first such cell in row-major order. A cell with zero legal
    digits is returned immediately: it proves the board is a dead end, so there
    is no point looking further.
    """
    best: Optional[CellChoice] = None
    for r, c in empty_cells(board):
        candidates = legal_digits(board, r, c)
        if not candidates:
            return CellChoice((r, c), candidates)
        if best is None or len(candidates) < len(best.candidates):
            best = CellChoice((r, c), candidates)
    return best


STRATEGIES: dict[str, CellStrategy] = {
    "first_empty": first_empty,
    "mrv": mrv,
}


def get_strategy(strategy: Union[str, CellStrategy]) -> tuple[str, CellStrategy]:
    """Resolve a strategy name (or callable) to ``(name, function)``."""
    if callable(strategy):
        return getattr(strategy, "__name__", "custom"), strategy
    try:
        return strategy, STRATEGIES[strategy]
    except KeyError:
        raise ValueError(
            f"unknown cell strategy {strategy!r}; choose one of {sorted(STRATEGIES)}"
        ) from None
