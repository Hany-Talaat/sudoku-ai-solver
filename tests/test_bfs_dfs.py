"""Tests for Phase 3: node, cell strategies, shared engine, BFS and DFS."""

import pytest

from src.core.cell_strategy import CellChoice, first_empty, get_strategy, mrv
from src.core.node import Node
from src.core.state import (
    empty_cells,
    from_string,
    is_goal,
    make_board,
)
from src.puzzles.loader import load_puzzle
from src.search import bfs, dfs
from src.search.search_core import (
    FifoFrontier,
    LifoFrontier,
    STATUS_LIMIT_REACHED,
    STATUS_NO_SOLUTION,
    STATUS_SOLVED,
)

ALGORITHMS = [bfs, dfs]
STRATEGIES = ["first_empty", "mrv"]
IDS_4X4 = [f"4x4_{i}" for i in range(1, 6)]
IDS_9X9 = [f"{d}_{i}" for d in ("easy", "medium", "hard") for i in range(1, 6)]
IDS_EASY = [f"easy_{i}" for i in range(1, 6)]
STAT_FIELDS = {"status", "algorithm", "strategy", "nodes_expanded",
               "nodes_generated", "max_frontier", "max_depth", "time",
               "path_cost", "path", "duplicates_skipped"}
EVENT_FIELDS = {
    "pick_cell": {"cell", "candidates", "strategy"},
    "try": {"cell", "digit", "depth"},
    "place": {"cell", "digit", "depth"},
    "dead_end": {"cell", "reason", "culprits"},
    "backtrack": {"cell", "digit", "to_depth"},
    "goal": set(),
}

# Consistent clues, but cell (0, 3) can only be 4 and column 3 already has a 4.
DEAD_END_4 = from_string("1230 0004 0000 0000")
# Inconsistent clues: two 1s in the first row.
BROKEN_4 = from_string("1100 0000 0000 0000")


def assert_valid_solution(puzzle, solution):
    assert solution is not None
    assert is_goal(solution)
    for r, row in enumerate(puzzle):
        for c, given in enumerate(row):
            if given != 0:
                assert solution[r][c] == given  # clues are never modified


# ------------------------------- node ------------------------------------- #

def test_node_path_and_actions():
    root = Node(make_board([[0] * 4 for _ in range(4)]))
    a = root.child(root.state, (0, 0, 1), step_cost=1)
    b = a.child(root.state, (0, 1, 2), step_cost=2)
    assert root.parent is None and root.action is None and root.depth == 0
    assert (b.depth, b.path_cost) == (2, 3)
    assert b.path() == [root, a, b]
    assert b.actions() == [(0, 0, 1), (0, 1, 2)]


# ---------------------------- cell strategies ----------------------------- #

def test_first_empty_is_row_major():
    board = from_string("1200 3412 0143 4321")
    choice = first_empty(board)
    assert choice.cell == (0, 2)
    assert choice.candidates == (3,)


def test_mrv_picks_fewest_candidates_with_row_major_ties():
    board = from_string("0034 3412 0143 4321")  # (0,0)->{1,2}, (0,1)->{2}, (2,0)->{2}
    assert first_empty(board).cell == (0, 0)
    choice = mrv(board)
    assert choice.cell == (0, 1)  # tie with (2,0): row-major first
    assert choice.candidates == (2,)


def test_strategies_report_dead_cells_and_full_boards():
    assert first_empty(DEAD_END_4).is_dead_end
    assert mrv(DEAD_END_4) == CellChoice((0, 3), ())
    solved = from_string("1234 3412 2143 4321")
    assert first_empty(solved) is None and mrv(solved) is None


def test_get_strategy_accepts_names_and_callables():
    assert get_strategy("mrv")[1] is mrv
    assert get_strategy(first_empty)[1] is first_empty
    with pytest.raises(ValueError):
        get_strategy("nope")


# ------------------------------ frontiers --------------------------------- #

def _nodes(k):
    board = make_board([[0] * 4 for _ in range(4)])
    return [Node(board, depth=i) for i in range(k)]


def test_fifo_frontier_is_first_in_first_out():
    f, nodes = FifoFrontier(), _nodes(3)
    f.extend(nodes)
    assert [f.pop() for _ in range(3)] == nodes and len(f) == 0


def test_lifo_frontier_pops_first_child_first():
    f, nodes = LifoFrontier(), _nodes(3)
    f.extend(nodes)  # children in digit order
    assert [f.pop() for _ in range(3)] == nodes  # smallest digit explored first
    f.extend(nodes[:1])
    f.extend(nodes[1:2])
    assert f.pop() is nodes[1]  # last in, first out across pushes


# --------------------------- solving puzzles ------------------------------ #

@pytest.mark.parametrize("algo", ALGORITHMS)
@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("pid", IDS_4X4)
def test_both_algorithms_solve_every_4x4(algo, strategy, pid):
    puzzle = load_puzzle(pid)
    solution, events, stats = algo.solve(puzzle, strategy, 10_000)
    assert stats["status"] == STATUS_SOLVED
    assert_valid_solution(puzzle, solution)


@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("pid", IDS_9X9)
def test_dfs_solves_all_15_puzzles(strategy, pid):
    puzzle = load_puzzle(pid)
    solution, _, stats = dfs.solve(puzzle, strategy, 100_000, record_events=False)
    assert stats["status"] == STATUS_SOLVED
    assert_valid_solution(puzzle, solution)


@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("pid", IDS_EASY)
def test_bfs_solves_easy_9x9(strategy, pid):
    puzzle = load_puzzle(pid)
    solution, _, stats = bfs.solve(puzzle, strategy, 50_000)
    assert stats["status"] == STATUS_SOLVED
    assert_valid_solution(puzzle, solution)


@pytest.mark.parametrize("algo", ALGORITHMS)
def test_solution_path_rebuilds_the_solution(algo):
    puzzle = load_puzzle("medium_1")
    solution, _, stats = algo.solve(puzzle, "mrv")
    assert len(stats["path"]) == len(empty_cells(puzzle)) == stats["path_cost"]
    rows = [list(r) for r in puzzle]
    for r, c, d in stats["path"]:
        assert rows[r][c] == 0
        rows[r][c] = d
    assert make_board(rows) == solution


@pytest.mark.parametrize("algo", ALGORITHMS)
def test_input_puzzle_is_not_modified(algo):
    as_lists = [list(row) for row in load_puzzle("easy_1")]
    snapshot = [list(row) for row in as_lists]
    algo.solve(as_lists, "mrv")
    assert as_lists == snapshot


@pytest.mark.parametrize("algo", ALGORITHMS)
def test_already_solved_puzzle_returns_itself(algo):
    solved = from_string("1234 3412 2143 4321")
    solution, events, stats = algo.solve(solved, "mrv", 0)
    assert solution == solved and stats["status"] == STATUS_SOLVED
    assert stats["nodes_expanded"] == 0 and events[-1]["type"] == "goal"


@pytest.mark.parametrize("algo", ALGORITHMS)
def test_visited_set_still_solves(algo):
    puzzle = load_puzzle("hard_1")
    solution, _, stats = algo.solve(puzzle, "mrv", use_visited=True)
    assert stats["status"] == STATUS_SOLVED and is_goal(solution)
    assert stats["duplicates_skipped"] >= 0


# ----------------------- unsolvable, limits, stats ------------------------ #

@pytest.mark.parametrize("algo", ALGORITHMS)
@pytest.mark.parametrize("strategy", STRATEGIES)
def test_dead_end_puzzle_empties_the_frontier(algo, strategy):
    solution, events, stats = algo.solve(DEAD_END_4, strategy, 1_000)
    assert solution is None and stats["status"] == STATUS_NO_SOLUTION
    assert stats["nodes_expanded"] == 1 and stats["path"] == []
    dead = [e for e in events if e["type"] == "dead_end"]
    assert len(dead) == 1 and dead[0]["cell"] == (0, 3)
    assert dead[0]["culprits"]  # cells that block the dead cell


@pytest.mark.parametrize("algo", ALGORITHMS)
def test_inconsistent_clues_have_no_solution(algo):
    solution, events, stats = algo.solve(BROKEN_4, "mrv", 1_000)
    assert solution is None and stats["status"] == STATUS_NO_SOLUTION
    assert stats["nodes_expanded"] == 0 and events == []


@pytest.mark.parametrize("algo", ALGORITHMS)
@pytest.mark.parametrize("limit", [0, 1, 5, 20])
def test_node_limit_is_respected(algo, limit):
    puzzle = load_puzzle("hard_1")
    solution, events, stats = algo.solve(puzzle, "first_empty", limit)
    assert solution is None and stats["status"] == STATUS_LIMIT_REACHED
    assert stats["nodes_expanded"] == limit
    assert stats["nodes_generated"] >= 1 and stats["time"] >= 0  # stats kept


def test_negative_node_limit_is_rejected():
    with pytest.raises(ValueError):
        dfs.solve(load_puzzle("4x4_1"), "mrv", -1)


@pytest.mark.parametrize("algo", ALGORITHMS)
def test_statistics_fields_and_consistency(algo):
    _, _, stats = algo.solve(load_puzzle("medium_2"), "mrv")
    assert STAT_FIELDS <= set(stats)
    assert stats["algorithm"] == algo.__name__.rsplit(".", 1)[-1]
    assert stats["strategy"] == "mrv"
    assert stats["nodes_generated"] >= stats["nodes_expanded"] > 0
    assert stats["max_frontier"] >= 1 and stats["max_depth"] >= 1
    assert isinstance(stats["time"], float)


def test_solve_signature_is_interchangeable():
    puzzle = load_puzzle("4x4_2")
    for algo in ALGORITHMS:
        solution, events, stats = algo.solve(puzzle, "mrv", 1_000)
        assert isinstance(events, list) and isinstance(stats, dict)


def test_search_is_deterministic():
    puzzle = load_puzzle("hard_2")
    for algo in ALGORITHMS:
        a = algo.solve(puzzle, "first_empty", 50_000)
        b = algo.solve(puzzle, "first_empty", 50_000)
        assert a[0] == b[0] and a[1] == b[1]
        assert {**a[2], "time": 0} == {**b[2], "time": 0}


def test_bfs_and_dfs_differ_in_frontier_behaviour():
    puzzle = load_puzzle("hard_1")
    _, _, s_bfs = bfs.solve(puzzle, "mrv", record_events=False)
    _, _, s_dfs = dfs.solve(puzzle, "mrv", record_events=False)
    assert s_bfs["max_frontier"] > s_dfs["max_frontier"]  # BFS keeps whole levels


# -------------------------------- events ---------------------------------- #

@pytest.mark.parametrize("algo", ALGORITHMS)
def test_events_have_the_documented_format(algo):
    _, events, _ = algo.solve(load_puzzle("4x4_3"), "mrv")
    assert events[0]["type"] == "pick_cell" and events[-1]["type"] == "goal"
    seen = set()
    for e in events:
        assert e["type"] in EVENT_FIELDS
        assert {"type", "frontier_size", "nodes_expanded"} <= set(e)
        assert EVENT_FIELDS[e["type"]] <= set(e)
        seen.add(e["type"])
    assert {"pick_cell", "try", "place", "goal"} <= seen


def test_events_include_dead_end_and_backtrack_on_a_real_mistake():
    # First-empty ordering makes wrong guesses on this puzzle (166 expansions
    # for 45 empty cells), so DFS must hit dead ends and undo placements.
    puzzle = load_puzzle("medium_1")
    solution, events, stats = dfs.solve(puzzle, "first_empty")
    assert stats["status"] == STATUS_SOLVED
    dead = [e for e in events if e["type"] == "dead_end"]
    assert dead and any(e["type"] == "backtrack" for e in events)
    for e in dead:
        assert puzzle[e["cell"][0]][e["cell"][1]] == 0 and e["culprits"]


@pytest.mark.parametrize("algo", ALGORITHMS)
@pytest.mark.parametrize("pid", ["4x4_4", "medium_3"])
def test_replaying_events_rebuilds_the_solution(algo, pid):
    puzzle = load_puzzle(pid)
    solution, events, _ = algo.solve(puzzle, "mrv")
    rows = [list(r) for r in puzzle]
    for e in events:
        r, c = e.get("cell", (0, 0))
        if e["type"] == "place":
            assert rows[r][c] == 0
            rows[r][c] = e["digit"]
        elif e["type"] == "backtrack":
            assert rows[r][c] == e["digit"]
            rows[r][c] = 0
    assert make_board(rows) == solution


def test_dfs_tries_smallest_digit_first():
    puzzle = load_puzzle("hard_1")
    _, events, _ = dfs.solve(puzzle, "first_empty", 3)
    first_pick = events[0]
    first_place = next(e for e in events if e["type"] == "place")
    assert first_place["digit"] == first_pick["candidates"][0]


def test_record_events_false_returns_no_events():
    _, events, stats = dfs.solve(load_puzzle("4x4_1"), "mrv", record_events=False)
    assert events == [] and stats["status"] == STATUS_SOLVED
