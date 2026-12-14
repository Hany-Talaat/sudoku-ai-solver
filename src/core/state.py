"""Core Sudoku state and helper functions (Phase 1).

This module is the shared definition of the problem. Every other module
(generator, search algorithms, visualization, UI) is written against it.
Any change here needs the agreement of the whole team.

Representation
--------------
A state (board) is a tuple of tuples of ints:

    * ``0`` means an empty cell, ``1..N`` is a placed digit.
    * Immutable and hashable, so it can be stored in a visited set.
    * The board size ``N`` is a parameter. Supported sizes: 4 (2x2 boxes)
      and 9 (3x3 boxes). It is inferred from the board itself.

Problem formulation (summary, full version in docs/01_formulation.md)
---------------------------------------------------------------------
    State          : the board.
    Initial state  : the puzzle with its given digits.
    Action         : ``(r, c, d)``, put digit ``d`` in the empty cell (r, c),
                     allowed only if ``d`` is not already in that row, column
                     or box.
    Transition     : ``apply(board, action)`` returns a NEW board with that
                     one cell filled. The old board is never modified.
    Goal test      : ``is_goal(board)``.
    Path cost      : placing a digit in a cell that had k legal digits costs k
                     (implemented later in src/core/cost.py, Phase 4).
"""

from __future__ import annotations

from math import isqrt
from typing import Sequence

# --------------------------------------------------------------------------- #
# Types
# --------------------------------------------------------------------------- #

Board = tuple[tuple[int, ...], ...]
Cell = tuple[int, int]  # (row, col)
Action = tuple[int, int, int]  # (row, col, digit)

EMPTY = 0
SUPPORTED_SIZES = (4, 9)


# --------------------------------------------------------------------------- #
# Construction and validation of boards
# --------------------------------------------------------------------------- #

def make_board(rows: Sequence[Sequence[int]]) -> Board:
    """Build an immutable board from any nested sequence of ints.

    Raises ``ValueError`` if the shape is not a supported square size or if a
    value is outside ``0..N``.
    """
    board: Board = tuple(tuple(int(v) for v in row) for row in rows)
    n = len(board)
    if n not in SUPPORTED_SIZES:
        raise ValueError(f"unsupported board size {n}; use one of {SUPPORTED_SIZES}")
    for row in board:
        if len(row) != n:
            raise ValueError(f"board must be square ({n}x{n})")
        for v in row:
            if not 0 <= v <= n:
                raise ValueError(f"cell value {v} is outside 0..{n}")
    return board


def empty_board(n: int = 9) -> Board:
    """An all-empty board of size ``n``."""
    return make_board([[EMPTY] * n for _ in range(n)])


def from_string(text: str) -> Board:
    """Parse a board from a string. ``0`` or ``.`` mean empty.

    Whitespace is ignored. The string must hold exactly 16 or 81 symbols.
    Example (4x4): ``"1200 3400 0000 0000"``.
    """
    symbols = [ch for ch in text if not ch.isspace()]
    n = isqrt(len(symbols))
    if n * n != len(symbols) or n not in SUPPORTED_SIZES:
        raise ValueError(f"expected 16 or 81 cells, got {len(symbols)}")
    values = [EMPTY if ch == "." else int(ch) for ch in symbols]
    return make_board([values[i * n:(i + 1) * n] for i in range(n)])


def to_string(board: Board) -> str:
    """Inverse of ``from_string`` (empty cells written as ``0``)."""
    return "".join(str(v) for row in board for v in row)


def format_board(board: Board) -> str:
    """Human-readable text drawing of a board, for debugging and logs."""
    n = size(board)
    b = box_size(n)
    lines = []
    for r, row in enumerate(board):
        if r > 0 and r % b == 0:
            lines.append("-" * (2 * n + 2 * (n // b) - 3))
        parts = []
        for c, v in enumerate(row):
            if c > 0 and c % b == 0:
                parts.append("|")
            parts.append("." if v == EMPTY else str(v))
        lines.append(" ".join(parts))
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# Geometry
# --------------------------------------------------------------------------- #

def size(board: Board) -> int:
    """Board side length N (4 or 9)."""
    return len(board)


def box_size(n: int) -> int:
    """Side of one box: 2 for a 4x4 board, 3 for a 9x9 board."""
    if n not in SUPPORTED_SIZES:
        raise ValueError(f"unsupported board size {n}; use one of {SUPPORTED_SIZES}")
    return isqrt(n)


def box_index(r: int, c: int, n: int) -> int:
    """Index (0..N-1, row-major) of the box that contains cell (r, c)."""
    b = box_size(n)
    return (r // b) * b + (c // b)


def row_cells(r: int, n: int) -> list[Cell]:
    """All cells of row ``r``."""
    return [(r, c) for c in range(n)]


def col_cells(c: int, n: int) -> list[Cell]:
    """All cells of column ``c``."""
    return [(r, c) for r in range(n)]


def box_cells(r: int, c: int, n: int) -> list[Cell]:
    """All cells of the box that contains (r, c)."""
    b = box_size(n)
    r0, c0 = (r // b) * b, (c // b) * b
    return [(r0 + i, c0 + j) for i in range(b) for j in range(b)]


def peers(r: int, c: int, n: int) -> set[Cell]:
    """Cells sharing a row, column or box with (r, c), excluding (r, c)."""
    cells = set(row_cells(r, n)) | set(col_cells(c, n)) | set(box_cells(r, c, n))
    cells.discard((r, c))
    return cells


# --------------------------------------------------------------------------- #
# The five required helpers
# --------------------------------------------------------------------------- #

def legal_digits(board: Board, r: int, c: int) -> tuple[int, ...]:
    """Digits that may be placed in cell (r, c), in increasing order.

    A digit is legal if it does not already appear in the same row, column or
    box. A cell that is already filled has no legal digits (returns ``()``).
    """
    n = size(board)
    if board[r][c] != EMPTY:
        return ()
    used = {board[pr][pc] for pr, pc in peers(r, c, n)}
    return tuple(d for d in range(1, n + 1) if d not in used)


def empty_cells(board: Board) -> list[Cell]:
    """All empty cells in row-major order (top-left to bottom-right)."""
    n = size(board)
    return [(r, c) for r in range(n) for c in range(n) if board[r][c] == EMPTY]


def apply(board: Board, action: Action) -> Board:
    """Transition function: return a NEW board with the action applied.

    ``action`` is ``(r, c, d)``. The input board is never modified.
    Raises ``ValueError`` if the cell is not empty or the digit is not legal,
    so an illegal move can never create a state.
    """
    r, c, d = action
    n = size(board)
    if not (0 <= r < n and 0 <= c < n):
        raise ValueError(f"cell ({r}, {c}) is outside the {n}x{n} board")
    if board[r][c] != EMPTY:
        raise ValueError(f"cell ({r}, {c}) is not empty")
    if d not in legal_digits(board, r, c):
        raise ValueError(f"digit {d} is not legal in cell ({r}, {c})")
    new_row = board[r][:c] + (d,) + board[r][c + 1:]
    return board[:r] + (new_row,) + board[r + 1:]


def is_consistent(board: Board) -> bool:
    """True if no row, column or box contains a repeated digit.

    Empty cells are ignored, so a partial board can be consistent.
    """
    n = size(board)
    b = box_size(n)
    groups: list[list[int]] = []
    groups.extend(list(board[r]) for r in range(n))
    groups.extend([board[r][c] for r in range(n)] for c in range(n))
    for br in range(0, n, b):
        for bc in range(0, n, b):
            groups.append([board[r][c] for r in range(br, br + b) for c in range(bc, bc + b)])
    for group in groups:
        digits = [v for v in group if v != EMPTY]
        if len(digits) != len(set(digits)):
            return False
    return True


def is_goal(board: Board) -> bool:
    """Goal test: no empty cells left and every row, column and box holds
    each digit exactly once."""
    if any(v == EMPTY for row in board for v in row):
        return False
    return is_consistent(board)


# --------------------------------------------------------------------------- #
# Small helpers used by later phases
# --------------------------------------------------------------------------- #

def legal_actions(board: Board, cell: Cell) -> list[Action]:
    """One action ``(r, c, d)`` per legal digit of ``cell``."""
    r, c = cell
    return [(r, c, d) for d in legal_digits(board, r, c)]


def is_dead_end(board: Board) -> bool:
    """True if some empty cell has no legal digit (the board cannot be
    completed). This is the "mistake" the interface highlights in red."""
    return any(not legal_digits(board, r, c) for r, c in empty_cells(board))
