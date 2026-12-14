"""Tests for Phase 5: heuristics, Greedy, A* and the registry."""

from functools import lru_cache

import pytest

from src.core.cell_strategy import get_strategy
from src.core.cost import candidate_cost
from src.core.state import apply, empty_cells, from_string, is_goal
from src.puzzles.loader import load_puzzle
from src.search import astar, greedy
from src.search.heuristics import get_heuristic, h1, h2, h3
from src.search.registry import ALGORITHMS, solve

IDS_4X4 = [f"4x4_{i}" for i in range(1, 6)]
IDS_9X9 = [f"{d}_{i}" for d in ("easy", "medium", "hard") for i in range(1, 6)]
STRATEGIES = ["first_empty", "mrv"]
# Two solutions with different costs: Greedy pays 8, A* pays 7.
TRACE_BOARD = from_string("1030 3000 2143 4301")
SOLVED = from_string("1234 3412 2143 4321")


def true_cost(board, strategy_name):
    """h*: cheapest cost to a solution, by exhaustive search."""
    strategy = get_strategy(strategy_name)[1]

    @lru_cache(maxsize=None)
    def best(b):
        if is_goal(b):
            return 0
        choice = strategy(b)
        r, c = choice.cell
        return min((candidate_cost(choice, d) + best(apply(b, (r, c, d)))
                    for d in choice.candidates), default=float("inf"))

    return best(board)


def test_heuristics_are_zero_on_goal():
    assert h1(SOLVED) == h2(SOLVED) == h3(SOLVED) == 0


def test_heuristic_values():
    assert h1(TRACE_BOARD) == 6
    assert h2(TRACE_BOARD) == 11
    assert h3(TRACE_BOARD) == 1


@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("puzzle_id", IDS_4X4 + ["easy_1", "medium_1"])
def test_h1_admissible_and_h2_upper_bound(puzzle_id, strategy):
    board = load_puzzle(puzzle_id)
    cost = true_cost(board, strategy)
    assert h1(board) <= cost <= h2(board)


def test_h2_is_not_admissible():
    assert h2(TRACE_BOARD) > true_cost(TRACE_BOARD, "first_empty")


def test_h1_consistent():
    choice = get_strategy("first_empty")[1](TRACE_BOARD)
    for d in choice.candidates:
        child = apply(TRACE_BOARD, (*choice.cell, d))
        assert h1(TRACE_BOARD) <= candidate_cost(choice, d) + h1(child)


def test_unknown_heuristic():
    with pytest.raises(ValueError):
        get_heuristic("h9")


@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("module", [greedy, astar])
@pytest.mark.parametrize("puzzle_id", IDS_4X4 + IDS_9X9)
def test_solves_all_puzzles(puzzle_id, module, strategy):
    puzzle = load_puzzle(puzzle_id)
    solution, _, stats = module.solve(puzzle, strategy, record_events=False)
    assert stats["status"] == "solved"
    assert is_goal(solution)
    assert all(v == 0 or v == solution[r][c]
               for r, row in enumerate(puzzle) for c, v in enumerate(row))


def test_astar_optimal_greedy_not():
    optimum = true_cost(TRACE_BOARD, "first_empty")
    a = astar.solve(TRACE_BOARD, "first_empty")[2]
    g = greedy.solve(TRACE_BOARD, "first_empty")[2]
    assert a["path_cost"] == optimum == 7
    assert g["path_cost"] == 8


def test_path_cost_is_sum_of_candidate_counts():
    _, events, stats = astar.solve(TRACE_BOARD, "first_empty")
    board, total = TRACE_BOARD, 0
    for action in stats["path"]:
        choice = get_strategy("first_empty")[1](board)
        total += len(choice.candidates)
        board = apply(board, action)
    assert total == stats["path_cost"]


@pytest.mark.parametrize("module", [greedy, astar])
def test_events_carry_scores(module):
    _, events, stats = module.solve(TRACE_BOARD, "first_empty")
    scored = [e for e in events if e["type"] in ("pick_cell", "try", "dead_end")]
    assert scored
    assert all(e["f"] == e["g"] + e["h"] for e in scored)
    assert events[-1]["type"] == "goal"
    assert stats["heuristic"] in ("h1", "h2")


def test_deterministic():
    puzzle = load_puzzle("hard_1")
    assert astar.solve(puzzle)[1] == astar.solve(puzzle)[1]


@pytest.mark.parametrize("module", [greedy, astar])
def test_node_limit(module):
    _, _, stats = module.solve(load_puzzle("hard_1"), node_limit=3)
    assert stats["status"] == "limit_reached"
    assert stats["nodes_expanded"] == 3


@pytest.mark.parametrize("module", [greedy, astar])
def test_no_solution(module):
    _, _, stats = module.solve(from_string("1230 0004 0000 0000"))
    assert stats["status"] == "no_solution"


def test_registry():
    assert {"bfs", "dfs", "greedy", "astar"} <= set(ALGORITHMS)
    for name in ALGORITHMS:
        assert solve(name, load_puzzle("4x4_1"))[2]["status"] == "solved"
