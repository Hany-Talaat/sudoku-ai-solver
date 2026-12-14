"""Tests for Phase 4: cost model, priority frontier, and UCS."""

import pytest

from src.core.cell_strategy import CellChoice, get_strategy
from src.core.cost import COST_MODELS, candidate_cost, unit_cost
from src.core.node import Node
from src.core.state import (
    apply,
    empty_cells,
    from_string,
    is_goal,
    legal_digits,
    make_board,
)
from src.puzzles.loader import load_puzzle
from src.search import bfs, dfs, ucs
from src.search.search_core import (
    STATUS_LIMIT_REACHED,
    STATUS_NO_SOLUTION,
    STATUS_SOLVED,
    search,
)
from src.search.ucs import PriorityFrontier, g_priority

IDS_4X4 = [f"4x4_{i}" for i in range(1, 6)]
IDS_EASY = [f"easy_{i}" for i in range(1, 6)]
STRATEGIES = ["first_empty", "mrv"]
STAT_FIELDS = {"status", "algorithm", "strategy", "nodes_expanded", "nodes_generated",
               "max_frontier", "max_depth", "time", "path_cost", "path",
               "duplicates_skipped"}
EVENT_FIELDS = {
    "pick_cell": {"cell", "candidates", "strategy"},
    "try": {"cell", "digit", "depth"},
    "place": {"cell", "digit", "depth"},
    "dead_end": {"cell", "reason", "culprits"},
    "backtrack": {"cell", "digit", "to_depth"},
    "goal": set(),
}

# Trace puzzle used in docs/04_trace_bfs_dfs_ucs.md (4x4, 6 empty cells).
TRACE_PUZZLE = from_string("0014 1423 4030 0041")
# Consistent clues, but cell (0, 3) can only be 4 and column 3 already has a 4.
DEAD_END_4 = from_string("1230 0004 0000 0000")

# Letter names used in the hand trace (see the trace document).
TRACE_NAMES = {
    "R": "R", "00=2": "A", "00=3": "B", "00=2,01=3": "A1", "00=3,01=2": "B1",
    "00=2,01=3,21=1": "A11", "00=2,01=3,21=2": "A12", "00=3,01=2,21=1": "B11",
    "00=2,01=3,21=1,23=2": "A111", "00=3,01=2,21=1,23=2": "B111",
    "00=2,01=3,21=1,23=2,30=3": "A1111", "00=3,01=2,21=1,23=2,30=2": "B1111",
    "00=2,01=3,21=1,23=2,30=3,31=2": "A*", "00=3,01=2,21=1,23=2,30=2,31=3": "B*",
}


def assert_valid_solution(puzzle, solution):
    assert solution is not None
    assert is_goal(solution)
    for r, row in enumerate(puzzle):
        for c, given in enumerate(row):
            if given != 0:
                assert solution[r][c] == given  # clues are never modified


def cost_of_actions(puzzle, actions):
    """Recompute the path cost of a list of (r, c, d) with the k-legal-digits model."""
    board = make_board(puzzle)
    total = 0
    for r, c, d in actions:
        total += len(legal_digits(board, r, c))
        board = apply(board, (r, c, d))
    return total


def min_cost_over_all_solutions(puzzle, strategy_name):
    """Brute force: enumerate every leaf of the search tree and take the cheapest."""
    strategy = get_strategy(strategy_name)[1]
    best = None

    def walk(board, g):
        nonlocal best
        if is_goal(board):
            best = g if best is None else min(best, g)
            return
        choice = strategy(board)
        if choice is None or choice.is_dead_end:
            return
        r, c = choice.cell
        for d in choice.candidates:
            walk(apply(board, (r, c, d)), g + len(choice.candidates))

    walk(make_board(puzzle), 0)
    return best


class RecordingFrontier:
    """Wraps a frontier and records every pop, to check the order of expansion."""

    def __init__(self, inner):
        self.inner = inner
        self.popped: list[Node] = []

    def extend(self, nodes):
        self.inner.extend(nodes)

    def pop(self):
        node = self.inner.pop()
        self.popped.append(node)
        return node

    def __len__(self):
        return len(self.inner)


def label(node):
    return ",".join(f"{r}{c}={d}" for r, c, d in node.actions()) or "R"


# ------------------------------ cost model ------------------------------- #

def test_candidate_cost_is_number_of_legal_digits():
    choice = CellChoice((0, 0), (1, 2, 3))
    assert candidate_cost(choice, 2) == 3
    assert isinstance(candidate_cost(choice, 2), int)


def test_forced_move_costs_one():
    choice = CellChoice((0, 0), (4,))
    assert candidate_cost(choice, 4) == 1


def test_unit_cost_is_always_one():
    choice = CellChoice((0, 0), (1, 2, 3, 4))
    assert unit_cost(choice, 1) == 1


def test_cost_models_registry():
    assert COST_MODELS["candidates"] is candidate_cost
    assert COST_MODELS["unit"] is unit_cost


# ----------------------------- priority frontier ------------------------- #

def _node(cost, digit):
    root = Node(make_board([[0] * 4 for _ in range(4)]))
    return root.child(root.state, (0, 0, digit), step_cost=cost)


def test_priority_frontier_pops_smallest_cost_first():
    frontier = PriorityFrontier(g_priority)
    frontier.extend([_node(3, 1), _node(1, 2), _node(2, 3)])
    popped = [frontier.pop().path_cost for _ in range(3)]
    assert popped == [1, 2, 3]


def test_priority_frontier_breaks_ties_in_push_order():
    frontier = PriorityFrontier(g_priority)
    first, second, third = _node(2, 1), _node(2, 2), _node(2, 3)
    frontier.extend([first, second, third])
    assert [frontier.pop() for _ in range(3)] == [first, second, third]


def test_priority_frontier_len():
    frontier = PriorityFrontier(g_priority)
    assert len(frontier) == 0
    frontier.extend([_node(1, 1), _node(1, 2)])
    assert len(frontier) == 2
    frontier.pop()
    assert len(frontier) == 1


# ------------------------------ UCS: solving ----------------------------- #

@pytest.mark.parametrize("pid", IDS_4X4)
@pytest.mark.parametrize("strategy", STRATEGIES)
def test_ucs_solves_all_4x4_puzzles(pid, strategy):
    puzzle = load_puzzle(pid)
    solution, events, stats = ucs.solve(puzzle, strategy, node_limit=200_000)
    assert stats["status"] == STATUS_SOLVED
    assert_valid_solution(puzzle, solution)


@pytest.mark.parametrize("pid", IDS_EASY + ["medium_1", "medium_2"])
def test_ucs_solves_easy_and_some_medium_9x9_with_mrv(pid):
    puzzle = load_puzzle(pid)
    solution, _, stats = ucs.solve(puzzle, "mrv", node_limit=200_000,
                                   record_events=False)
    assert stats["status"] == STATUS_SOLVED
    assert_valid_solution(puzzle, solution)


def test_unsolvable_puzzle_reports_no_solution():
    solution, _, stats = ucs.solve(DEAD_END_4, "first_empty", node_limit=1000)
    assert solution is None
    assert stats["status"] == STATUS_NO_SOLUTION
    assert stats["path"] == []
    assert stats["path_cost"] is None


def test_node_limit_is_respected():
    puzzle = load_puzzle("hard_1")
    _, _, stats = ucs.solve(puzzle, "first_empty", node_limit=5, record_events=False)
    assert stats["status"] == STATUS_LIMIT_REACHED
    assert stats["nodes_expanded"] == 5


def test_stats_have_all_fields():
    _, _, stats = ucs.solve(load_puzzle("4x4_1"), "mrv")
    assert set(stats) == STAT_FIELDS
    assert stats["algorithm"] == "ucs"


def test_same_puzzle_gives_same_run():
    puzzle = load_puzzle("4x4_2")
    _, ev1, st1 = ucs.solve(puzzle, "first_empty")
    _, ev2, st2 = ucs.solve(puzzle, "first_empty")
    assert ev1 == ev2
    assert st1["path"] == st2["path"]


# ------------------------- UCS: cost and optimality ---------------------- #

@pytest.mark.parametrize("pid", IDS_4X4)
@pytest.mark.parametrize("strategy", STRATEGIES)
def test_path_cost_equals_sum_of_candidate_counts(pid, strategy):
    puzzle = load_puzzle(pid)
    _, _, stats = ucs.solve(puzzle, strategy, record_events=False)
    assert stats["path_cost"] == cost_of_actions(puzzle, stats["path"])


@pytest.mark.parametrize("pid", IDS_4X4)
@pytest.mark.parametrize("strategy", STRATEGIES)
def test_ucs_returns_the_cheapest_solution(pid, strategy):
    puzzle = load_puzzle(pid)
    _, _, stats = ucs.solve(puzzle, strategy, record_events=False)
    assert stats["path_cost"] == min_cost_over_all_solutions(puzzle, strategy)


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_ucs_is_cheaper_than_dfs_when_dfs_takes_a_costly_branch(strategy):
    # The first solution DFS meets costs 8; the cheapest costs 7.
    _, _, ucs_stats = ucs.solve(TRACE_PUZZLE, strategy, record_events=False)
    _, _, dfs_stats = dfs.solve(TRACE_PUZZLE, strategy, record_events=False)
    dfs_cost = cost_of_actions(TRACE_PUZZLE, dfs_stats["path"])
    assert ucs_stats["path_cost"] <= dfs_cost


def test_trace_puzzle_costs_match_hand_trace():
    _, _, stats = ucs.solve(TRACE_PUZZLE, "first_empty", record_events=False)
    assert stats["path_cost"] == 7
    assert min_cost_over_all_solutions(TRACE_PUZZLE, "first_empty") == 7
    assert cost_of_actions(TRACE_PUZZLE, dfs.solve(TRACE_PUZZLE, "first_empty",
                                                   record_events=False)[2]["path"]) == 8


def test_expanded_costs_never_decrease():
    """UCS property: nodes leave the frontier in non-decreasing path cost order."""
    rec = RecordingFrontier(PriorityFrontier(g_priority))
    for puzzle in (load_puzzle("4x4_1"), load_puzzle("medium_1"), TRACE_PUZZLE):
        rec.popped.clear()
        search(puzzle, rec, "first_empty", 200_000, algorithm="ucs",
               record_events=False, step_cost=candidate_cost)
        costs = [n.path_cost for n in rec.popped]
        assert costs == sorted(costs)


# --------------------- UCS: the hand trace matches the code --------------- #

def test_trace_pop_order_matches_hand_trace():
    rec = RecordingFrontier(PriorityFrontier(g_priority))
    search(TRACE_PUZZLE, rec, "first_empty", 1000, algorithm="ucs",
           record_events=False, step_cost=candidate_cost)
    names = [TRACE_NAMES[label(n)] for n in rec.popped]
    assert names == ["R", "A", "B", "A1", "B1", "B11", "A11", "A12",
                     "B111", "A111", "B1111", "A1111", "B*"]


def test_trace_expansion_count_matches_hand_trace():
    _, _, stats = ucs.solve(TRACE_PUZZLE, "first_empty", record_events=False)
    assert stats["nodes_expanded"] == 12  # the goal node is popped, not expanded


def test_trace_bfs_and_dfs_return_costlier_solution():
    """BFS and DFS ignore the cost model; on this puzzle both return cost 8."""
    for module in (bfs, dfs):
        _, _, stats = module.solve(TRACE_PUZZLE, "first_empty", record_events=False)
        assert cost_of_actions(TRACE_PUZZLE, stats["path"]) == 8


# ------------------------------- events ----------------------------------- #

def test_events_have_documented_fields():
    _, events, _ = ucs.solve(TRACE_PUZZLE, "first_empty")
    assert events
    for event in events:
        assert {"type", "frontier_size", "nodes_expanded"} <= set(event)
        assert set(event) - {"type", "frontier_size", "nodes_expanded"} \
            == EVENT_FIELDS[event["type"]]


def test_dead_end_event_names_culprits():
    _, events, _ = ucs.solve(TRACE_PUZZLE, "first_empty")
    dead = [e for e in events if e["type"] == "dead_end"]
    assert dead, "the trace puzzle has the dead end A12"
    assert all(e["culprits"] for e in dead)


def test_record_events_false_returns_no_events():
    _, events, _ = ucs.solve(TRACE_PUZZLE, "first_empty", record_events=False)
    assert events == []
