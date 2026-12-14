"""Heuristics for informed search (Phase 5).

A heuristic is a function ``h(board) -> int``. The cost model is: placing a
digit in a cell that has k legal digits costs k. ``h*(board)`` is the cheapest
true cost from ``board`` to a solution. ``h`` is *admissible* if
``h(board) <= h*(board)`` for every board that can still be solved.

See docs/05_admissibility.md for the proofs and the table of examples.
"""

from __future__ import annotations

from typing import Callable, Union

from src.core.state import Board, empty_cells, legal_digits

Heuristic = Callable[[Board], int]


def h1(board: Board) -> int:
    """Number of empty cells.

    ADMISSIBLE and CONSISTENT. Every empty cell still needs one placement and
    every placement costs at least 1, so h1 never overestimates. One placement
    lowers h1 by exactly 1 and costs k >= 1, so h1(n) <= cost(n, n') + h1(n').
    Safe for A*.
    """
    return len(empty_cells(board))


def h2(board: Board) -> int:
    """Sum of the candidate counts of all empty cells.

    NOT ADMISSIBLE. Candidate counts shrink as cells are filled, so a cell that
    counts 3 now may cost only 1 when it is finally filled. On a solvable board
    h2 >= h*. Use it for Greedy only.
    """
    return sum(len(legal_digits(board, r, c)) for r, c in empty_cells(board))


def h3(board: Board) -> int:
    """Number of empty cells that have exactly one candidate.

    NOT A COST ESTIMATE (more forced cells is *better*), so admissibility does
    not apply and it is not offered as h. It is used as a tie-breaker: among
    nodes with equal priority, the one with MORE forced cells is expanded
    first. This does not affect A* optimality.
    """
    return sum(1 for r, c in empty_cells(board)
               if len(legal_digits(board, r, c)) == 1)


HEURISTICS: dict[str, Heuristic] = {"h1": h1, "h2": h2}

ADMISSIBLE: dict[str, bool] = {"h1": True, "h2": False}


def get_heuristic(heuristic: Union[str, Heuristic]) -> tuple[str, Heuristic]:
    """Resolve a heuristic name (or callable) to ``(name, function)``."""
    if callable(heuristic):
        return getattr(heuristic, "__name__", "custom"), heuristic
    try:
        return heuristic, HEURISTICS[heuristic]
    except KeyError:
        raise ValueError(
            f"unknown heuristic {heuristic!r}; choose one of {sorted(HEURISTICS)}"
        ) from None
