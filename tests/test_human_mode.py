"""Phase 7: human mode (no pygame needed)."""
from src.core.state import is_goal, legal_digits
from src.puzzles.loader import load_puzzle
from src.search.registry import solve
from src.ui.human_mode import (ERROR, HINT, OK, WARNING, WIN, HumanGame, box_name,
                               explain_conflict, find_conflicts)


def _game(pid="easy_1"):
    puzzle = load_puzzle(pid)
    solution, _, _ = solve("dfs", puzzle, "mrv", 10_000, record_events=False)
    return HumanGame(puzzle, solution), puzzle, solution


def _first_empty(puzzle):
    return next((r, c) for r, row in enumerate(puzzle) for c, v in enumerate(row) if v == 0)


def _illegal(puzzle):
    for r, row in enumerate(puzzle):
        for c, v in enumerate(row):
            if v == 0:
                for d in range(1, 10):
                    if d not in legal_digits(puzzle, r, c):
                        return (r, c), d
    raise AssertionError


def test_box_names():
    assert box_name(0, 9) == "top-left" and box_name(4, 9) == "center"
    assert box_name(8, 9) == "bottom-right" and box_name(3, 4) == "bottom-right"


def test_rule_breaking_digit_is_refused_and_explained():
    g, puzzle, _ = _game()
    cell, digit = _illegal(puzzle)
    res = g.place(digit, cell)
    assert not res.ok and res.kind == ERROR
    conflicts = find_conflicts(puzzle, cell, digit)
    assert any(name in res.message for name in ("row", "column", "box"))
    for name in conflicts:
        assert (f"row {cell[0]}" if name == "row" else f"column {cell[1]}" if name == "column"
                else "box") in res.message
    assert g.board == puzzle and g.rejected == 1
    assert res.cells and res.region            # the interface can outline and tint


def test_legal_digit_is_placed_and_can_be_overwritten():
    g, puzzle, solution = _game()
    cell = _first_empty(puzzle)
    d = solution[cell[0]][cell[1]]
    assert g.place(d, cell).ok and g.board[cell[0]][cell[1]] == d
    other = next(x for x in legal_digits(puzzle, *cell) if x != d)
    assert g.place(other, cell).ok           # its own digit never counts as a conflict


def test_givens_cannot_change():
    g, puzzle, _ = _game()
    given = next((r, c) for r, row in enumerate(puzzle) for c, v in enumerate(row) if v)
    assert not g.place(1, given).ok and not g.clear(given).ok
    assert g.board == puzzle


def test_clear_and_no_selection():
    g, puzzle, solution = _game()
    assert not g.place(1).ok                  # nothing selected
    cell = _first_empty(puzzle)
    g.select(cell)
    g.place(solution[cell[0]][cell[1]])
    assert g.clear().ok and g.board == puzzle


def test_hint_plays_the_solvers_digit():
    g, puzzle, solution = _game()
    res = g.hint()
    assert res.ok and res.kind in (HINT, WIN) and g.hints_used == 1
    r, c = res.hint_cell
    assert g.board[r][c] == solution[r][c] and puzzle[r][c] == 0


def test_hint_flags_a_legal_but_wrong_digit():
    g, puzzle, solution = _game()
    for r, row in enumerate(puzzle):
        for c, v in enumerate(row):
            if v == 0:
                wrong = [d for d in legal_digits(puzzle, r, c) if d != solution[r][c]]
                if wrong:
                    assert g.place(wrong[0], (r, c)).ok
                    res = g.hint()
                    assert not res.ok and res.kind == WARNING and (r, c) in res.cells
                    assert (r, c) in g.flagged and g.hints_used == 0
                    return
    raise AssertionError("puzzle has no cell with a legal wrong digit")


def test_hints_alone_solve_the_puzzle():
    g, puzzle, solution = _game("4x4_1")
    for _ in range(20):
        if g.is_solved:
            break
        assert g.hint().ok
    assert g.is_solved and is_goal(g.board)


def test_hint_waits_for_the_solver():
    g = HumanGame(load_puzzle("easy_1"))
    res = g.hint()
    assert not res.ok and "thinking" in res.message


def test_dead_end_after_a_wrong_digit_is_reported_like_the_ai_does():
    g, puzzle, solution = _game("medium_1")
    # try every legal-but-wrong digit until one creates a cell without candidates
    for r, row in enumerate(puzzle):
        for c, v in enumerate(row):
            if v == 0:
                for d in legal_digits(puzzle, r, c):
                    if d == solution[r][c]:
                        continue
                    g.reset()
                    res = g.place(d, (r, c))
                    if res.dead:
                        assert res.kind == WARNING and res.cells
                        assert not legal_digits(g.board, *res.dead)
                        return
    raise AssertionError("no immediate dead end found")


def test_win_message():
    g, puzzle, solution = _game("4x4_2")
    last = None
    for r, row in enumerate(puzzle):
        for c, v in enumerate(row):
            if v == 0:
                last = g.place(solution[r][c], (r, c))
    assert last.kind == WIN and g.is_solved


def test_selection_wraps_and_stays_on_board():
    g, _, _ = _game("4x4_1")
    g.select((0, 0))
    g.move_selection(-1, -1)
    assert g.selected == (3, 3)
    g.select((9, 9))
    assert g.selected is None
