"""Uniform-Cost Search (Phase 4).

UCS expands the node with the smallest path cost g(n) first. It uses the same
shared loop as BFS and DFS (``search_core.search``); only the frontier differs:
a binary heap ordered by ``(g, counter)``.

* ``g`` is the cost from the root (``Node.path_cost``), computed with the
  "k legal digits" model of ``src/core/cost.py``.
* ``counter`` is a running number given at push time. It breaks ties between
  nodes with the same g deterministically (earlier pushed = popped first), so
  the same puzzle always gives the same run, on every machine.

Why UCS is optimal here:

* the goal test runs when a node is POPPED, not when it is pushed. When the
  goal node leaves the heap, every other node in the heap has g at least as
  large, and every cost is >= 1, so no cheaper solution can still be hiding
  below it;
* the search tree is finite, so UCS always ends.

Note: ``search_core`` can drop duplicate boards with a visited set, but that
set is marked when a board is GENERATED, not when it is expanded. A later,
cheaper path to the same board would then be thrown away, which breaks the
optimality proof. For that reason this solver does not expose ``use_visited``.
"""

from __future__ import annotations

import heapq
import itertools
from typing import Any, Callable, Optional, Sequence, Union

from src.core.cell_strategy import CellStrategy
from src.core.cost import candidate_cost
from src.core.node import Node
from src.core.state import Board
from src.search.search_core import (
    DEFAULT_NODE_LIMIT,
    Event,
    search,
)


class PriorityFrontier:
    """Min-heap frontier ordered by ``(priority(node), counter)``.

    ``extend`` receives children in increasing digit order, so children with
    the same g come out in that order (the counter keeps insertion order).
    """

    def __init__(self, priority: Callable[[Node], float]) -> None:
        self._priority = priority
        self._heap: list[tuple[float, int, Node]] = []
        self._counter = itertools.count()

    def extend(self, nodes: Sequence[Node]) -> None:
        for node in nodes:
            heapq.heappush(self._heap, (self._priority(node), next(self._counter), node))

    def pop(self) -> Node:
        return heapq.heappop(self._heap)[2]

    def __len__(self) -> int:
        return len(self._heap)


def g_priority(node: Node) -> float:
    """UCS priority: the path cost from the root."""
    return node.path_cost


def solve(
    puzzle: Sequence[Sequence[int]],
    cell_strategy: Union[str, CellStrategy] = "mrv",
    node_limit: Optional[int] = DEFAULT_NODE_LIMIT,
    *,
    record_events: bool = True,
) -> tuple[Optional[Board], list[Event], dict[str, Any]]:
    """Solve ``puzzle`` with UCS. Returns ``(solution_or_None, events, stats)``.

    The cost model is ``candidate_cost`` (k legal digits per placement).
    ``stats["path_cost"]`` is the total cost of the returned solution, and it is
    the smallest total over all solutions reachable with this cell strategy.
    ``stats["status"]`` is ``"solved"``, ``"no_solution"`` or ``"limit_reached"``.
    """
    return search(
        puzzle,
        PriorityFrontier(g_priority),
        cell_strategy,
        node_limit,
        algorithm="ucs",
        record_events=record_events,
        use_visited=False,
        step_cost=candidate_cost,
    )
