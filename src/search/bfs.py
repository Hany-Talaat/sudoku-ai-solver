"""Breadth-First Search (Phase 3).

BFS expands nodes level by level using a FIFO queue (``collections.deque``).
In this project a level is "number of cells filled so far", so BFS fills every
board with 1 new digit, then every board with 2 new digits, and so on.

Properties (to confirm with the traces and benchmarks in the report):

* Complete: the search space is finite, so BFS always finds a solution if one
  exists (or proves there is none by emptying the frontier).
* Optimal only when all actions cost the same. Here every solution has the same
  depth, so with unit cost all solutions tie; with the Phase 4 cost model
  (k legal digits) BFS is NOT guaranteed to find the cheapest one.
* Memory-hungry: the frontier holds a whole level, which grows exponentially
  with depth. It is the algorithm most likely to hit ``node_limit`` on
  9x9 boards (use ``status == "limit_reached"`` to detect it).
"""

from __future__ import annotations

from typing import Any, Optional, Sequence, Union

from src.core.cell_strategy import CellStrategy
from src.core.state import Board
from src.search.search_core import (
    DEFAULT_NODE_LIMIT,
    Event,
    FifoFrontier,
    search,
)


def solve(
    puzzle: Sequence[Sequence[int]],
    cell_strategy: Union[str, CellStrategy] = "mrv",
    node_limit: Optional[int] = DEFAULT_NODE_LIMIT,
    *,
    record_events: bool = True,
    use_visited: bool = False,
) -> tuple[Optional[Board], list[Event], dict[str, Any]]:
    """Solve ``puzzle`` with BFS. Returns ``(solution_or_None, events, stats)``.

    ``stats["status"]`` tells why the search ended: ``"solved"``,
    ``"no_solution"`` or ``"limit_reached"``.
    """
    return search(puzzle, FifoFrontier(), cell_strategy, node_limit,
                  algorithm="bfs", record_events=record_events,
                  use_visited=use_visited)
