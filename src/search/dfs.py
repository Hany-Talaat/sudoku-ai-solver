"""Depth-First Search (Phase 3).

DFS expands the newest node first, using a LIFO stack. It follows one branch
down to a solution or a dead end, then backtracks to the most recent choice.

Child order (deterministic): for the chosen cell, digits are tried in
INCREASING order. The stack receives the children reversed, so the smallest
digit is popped first.

Properties (to confirm with the traces and benchmarks in the report):

* Complete here: the tree is finite (its depth equals the number of empty
  cells), so exhaustive DFS without an artificial depth cutoff always ends and
  finds a solution if one exists.
* Not optimal in general: it returns the first solution it meets, not the
  cheapest. Every solution fills the same number of cells, but that does not
  make DFS optimal once actions have different costs (Phase 4 cost model).
* Usually small memory: the frontier holds only the untried siblings along the
  current branch, about (depth x branching) nodes instead of a whole level.
"""

from __future__ import annotations

from typing import Any, Optional, Sequence, Union

from src.core.cell_strategy import CellStrategy
from src.core.state import Board
from src.search.search_core import (
    DEFAULT_NODE_LIMIT,
    Event,
    LifoFrontier,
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
    """Solve ``puzzle`` with DFS. Returns ``(solution_or_None, events, stats)``.

    ``stats["status"]`` tells why the search ended: ``"solved"``,
    ``"no_solution"`` or ``"limit_reached"``.
    """
    return search(puzzle, LifoFrontier(), cell_strategy, node_limit,
                  algorithm="dfs", record_events=record_events,
                  use_visited=use_visited)
