"""Unit tests for src/core/state.py (Phase 1)."""

import pytest

from src.core.state import (
    apply,
    box_cells,
    box_index,
    empty_board,
    empty_cells,
    format_board,
    from_string,
    is_consistent,
    is_dead_end,
    is_goal,
    legal_actions,
    legal_digits,
    make_board,
    peers,
    to_string,
)

# A complete valid 4x4 board and a complete valid 9x9 board.
SOLVED_4 = make_board([
    [1, 2, 3, 4],
    [3, 4, 1, 2],
    [2, 1, 4, 3],
    [4, 3, 2, 1],
])

SOLVED_9 = from_string(
    "534678912 672195348 198342567"
    "859761423 426853791 713924856"
    "961537284 287419635 345286179"
)

# The 4x4 mini puzzle drawn in docs/01_state_space.png.
# Empty cells: (0,0) -> {1,2}, (0,1) -> {2}, (2,0) -> {2}.
# Placing 2 in (0,0) is a mistake: cell (0,1) then has no legal digit.
PUZZLE_4 = make_board([
    [0, 0, 3, 4],
    [3, 4, 1, 2],
    [0, 1, 4, 3],
    [4, 3, 2, 1],
])


# ---------------------------- representation ------------------------------ #

def test_board_is_hashable_and_immutable():
    board = make_board([[0] * 4 for _ in range(4)])
    assert isinstance(board, tuple) and isinstance(board[0], tuple)
    assert hash(board) == hash(make_board([[0] * 4 for _ in range(4)]))
    assert len({board, board}) == 1  # usable in a visited set
    with pytest.raises(TypeError):
        board[0][0] = 1  # type: ignore[index]


def test_make_board_rejects_bad_shapes_and_values():
    with pytest.raises(ValueError):
        make_board([[0, 0, 0], [0, 0, 0], [0, 0, 0]])  # size 3 unsupported
    with pytest.raises(ValueError):
        make_board([[0] * 4, [0] * 4, [0] * 4, [0] * 3])  # not square
    with pytest.raises(ValueError):
        make_board([[5, 0, 0, 0]] + [[0] * 4 for _ in range(3)])  # 5 > N=4


def test_string_round_trip_4x4_and_9x9():
    assert from_string(to_string(SOLVED_4)) == SOLVED_4
    assert from_string(to_string(SOLVED_9)) == SOLVED_9
    assert from_string("1.00 3400 0000 0000")[0][1] == 0  # '.' means empty
    with pytest.raises(ValueError):
        from_string("123")


def test_format_board_shows_empty_as_dot():
    lines = format_board(PUZZLE_4).splitlines()
    assert lines[0] == ". . | 3 4"
    assert len(lines) == 5  # 4 rows + 1 separator


# -------------------------------- geometry -------------------------------- #

def test_box_index_and_cells():
    assert box_index(0, 0, 4) == 0
    assert box_index(1, 3, 4) == 1
    assert box_index(3, 0, 4) == 2
    assert box_index(4, 4, 9) == 4
    assert sorted(box_cells(4, 4, 9)) == [(r, c) for r in (3, 4, 5) for c in (3, 4, 5)]


def test_peers_count():
    assert len(peers(0, 0, 4)) == 7   # 3 row + 3 col + 1 box-only
    assert len(peers(4, 4, 9)) == 20  # 8 row + 8 col + 4 box-only
    assert (0, 0) not in peers(0, 0, 4)


# ------------------------------ legal_digits ------------------------------ #

def test_legal_digits_respects_row_column_and_box():
    assert legal_digits(PUZZLE_4, 0, 0) == (1, 2)
    assert legal_digits(PUZZLE_4, 0, 1) == (2,)
    assert legal_digits(PUZZLE_4, 2, 0) == (2,)


def test_legal_digits_blocked_by_row_column_and_box_separately():
    board = from_string("0" * 81)
    assert legal_digits(board, 4, 4) == tuple(range(1, 10))
    board = apply(board, (4, 0, 7))
    assert 7 not in legal_digits(board, 4, 8)  # same row
    assert 7 not in legal_digits(board, 0, 0)  # same column
    board = apply(board, (0, 5, 3))
    assert 3 not in legal_digits(board, 1, 4)  # same box
    assert 3 in legal_digits(board, 8, 8)      # unrelated cell is unaffected


def test_legal_digits_of_filled_cell_is_empty():
    assert legal_digits(SOLVED_4, 0, 0) == ()


def test_legal_digits_on_empty_board():
    assert legal_digits(empty_board(4), 0, 0) == (1, 2, 3, 4)


# ------------------------------- empty_cells ------------------------------ #

def test_empty_cells_row_major_order():
    assert empty_cells(PUZZLE_4) == [(0, 0), (0, 1), (2, 0)]
    assert empty_cells(SOLVED_4) == []
    assert len(empty_cells(empty_board(9))) == 81


# --------------------------------- apply ---------------------------------- #

def test_apply_returns_new_board_and_keeps_old_unchanged():
    new = apply(PUZZLE_4, (0, 1, 2))
    assert new[0][1] == 2
    assert PUZZLE_4[0][1] == 0          # original untouched
    assert new is not PUZZLE_4
    assert len(empty_cells(new)) == len(empty_cells(PUZZLE_4)) - 1


def test_apply_changes_exactly_one_cell():
    new = apply(PUZZLE_4, (2, 0, 2))
    diffs = [(r, c) for r in range(4) for c in range(4) if new[r][c] != PUZZLE_4[r][c]]
    assert diffs == [(2, 0)]


def test_apply_rejects_illegal_moves():
    with pytest.raises(ValueError):
        apply(PUZZLE_4, (0, 1, 3))   # 3 already in row 0
    with pytest.raises(ValueError):
        apply(PUZZLE_4, (0, 2, 1))   # cell (0,2) is not empty
    with pytest.raises(ValueError):
        apply(PUZZLE_4, (9, 9, 1))   # outside the board


def test_legal_actions_one_per_legal_digit():
    assert legal_actions(PUZZLE_4, (0, 0)) == [(0, 0, 1), (0, 0, 2)]
    assert legal_actions(PUZZLE_4, (0, 1)) == [(0, 1, 2)]
    assert legal_actions(empty_board(4), (0, 0)) == [(0, 0, d) for d in (1, 2, 3, 4)]


# ------------------------------ is_consistent ----------------------------- #

def test_is_consistent_accepts_partial_and_complete_boards():
    assert is_consistent(empty_board(4))
    assert is_consistent(PUZZLE_4)
    assert is_consistent(SOLVED_4)
    assert is_consistent(SOLVED_9)


def test_is_consistent_detects_row_column_and_box_duplicates():
    row_dup = make_board([[1, 1, 0, 0]] + [[0] * 4 for _ in range(3)])
    col_dup = make_board([[1, 0, 0, 0], [1, 0, 0, 0], [0] * 4, [0] * 4])
    box_dup = make_board([[1, 0, 0, 0], [0, 1, 0, 0], [0] * 4, [0] * 4])
    assert not is_consistent(row_dup)
    assert not is_consistent(col_dup)
    assert not is_consistent(box_dup)


# --------------------------------- is_goal -------------------------------- #

def test_is_goal_true_for_solved_boards():
    assert is_goal(SOLVED_4)
    assert is_goal(SOLVED_9)


def test_is_goal_false_when_cells_are_empty():
    assert not is_goal(PUZZLE_4)
    assert not is_goal(empty_board(9))


def test_is_goal_false_for_full_but_invalid_board():
    bad = make_board([[1, 2, 3, 4]] * 4)  # rows ok, columns repeat
    assert not is_goal(bad)


# ------------------------------- is_dead_end ------------------------------ #

def test_is_dead_end_detects_cell_without_legal_digit():
    assert not is_dead_end(PUZZLE_4)
    assert not is_dead_end(SOLVED_4)
    mistake = apply(PUZZLE_4, (0, 0, 2))   # cell (0,1) now has no legal digit
    assert legal_digits(mistake, 0, 1) == ()
    assert is_dead_end(mistake)


# ----------------------- end-to-end mini solve (4x4) ---------------------- #

def test_solution_path_reaches_goal_using_only_apply():
    board = PUZZLE_4
    for action in [(0, 0, 1), (0, 1, 2), (2, 0, 2)]:
        board = apply(board, action)
    assert is_goal(board)
    assert board == SOLVED_4


def test_wrong_branch_cannot_reach_goal():
    board = apply(PUZZLE_4, (0, 0, 2))
    assert is_dead_end(board)
    assert not is_goal(board)
    assert legal_actions(board, (0, 1)) == []
