"""Greedy best-first search (Phase 5): the frontier is ordered by h only.

* Optimal: No. It ignores the cost already paid (g).
* Complete: in general only with a visited set. In this project the search tree
  is finite and has no cycles, so without a node limit it also finishes.
* Default heuristic: h2. With h1 all siblings tie and deeper nodes always win,
  so Greedy behaves much like DFS.
"""

from __future__ import annotations

from typing import Any, Optional, Sequence, Union

from src.core.cell_strategy import CellStrategy
from src.core.state import Board
from src.search.heuristics import Heuristic
from src.search.astar import informed_search
from src.search.search_core import DEFAULT_NODE_LIMIT, Event


def solve(
    puzzle: Sequence[Sequence[int]],
    cell_strategy: Union[str, CellStrategy] = "mrv",
    node_limit: Optional[int] = DEFAULT_NODE_LIMIT,
    *,
    heuristic: Union[str, Heuristic] = "h2",
    tie_breaker: bool = True,
    record_events: bool = True,
    use_visited: bool = True,
) -> tuple[Optional[Board], list[Event], dict[str, Any]]:
    """Solve ``puzzle`` with Greedy. Returns ``(solution_or_None, events, stats)``."""
    return informed_search(
        puzzle, cell_strategy, node_limit, algorithm="greedy", use_g=False,
        heuristic=heuristic, tie_breaker=tie_breaker,
        record_events=record_events, use_visited=use_visited)
