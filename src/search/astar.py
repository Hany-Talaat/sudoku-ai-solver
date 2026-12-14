"""A* search (Phase 5): the frontier is ordered by f = g + h.

* Complete: Yes (finite search space).
* Optimal: Yes with an admissible h (h1). With a visited set h must also be
  consistent; h1 is. With h2 optimality is NOT guaranteed.
* The goal test happens at pop time (in the shared loop).

This module also holds ``PriorityFrontier`` and ``informed_search``, which
Greedy reuses.
"""

from __future__ import annotations

from heapq import heappop, heappush
from itertools import count
from typing import Any, Optional, Sequence, Union

from src.core.cell_strategy import CellStrategy
from src.core.cost import candidate_cost
from src.core.state import Board
from src.core.node import Node
from src.search.heuristics import Heuristic, get_heuristic, h3
from src.search.search_core import DEFAULT_NODE_LIMIT, Event, search


class PriorityFrontier:
    """Min-heap ordered by a priority key.

    Key for Greedy: ``(h, -h3, counter)``.
    Key for A*    : ``(g + h, h, -h3, counter)``.
    ``counter`` (insertion order) makes every run deterministic.
    With ``tie_breaker=False`` the ``-h3`` part is 0.
    """

    def __init__(self, heuristic: Heuristic, use_g: bool, tie_breaker: bool = True) -> None:
        self._h = heuristic
        self._use_g = use_g
        self._tie = tie_breaker
        self._heap: list[tuple[tuple, Node]] = []
        self._counter = count()
        self.popped: list[Node] = []
        self.pushed: list[Node] = []
        self.values: dict[Node, int] = {}

    def extend(self, nodes: Sequence[Node]) -> None:
        for node in nodes:
            h = self._h(node.state)
            tie = -h3(node.state) if self._tie else 0
            n = next(self._counter)
            key = (node.path_cost + h, h, tie, n) if self._use_g else (h, tie, n)
            self.values[node] = h
            self.pushed.append(node)
            heappush(self._heap, (key, node))  # counter is unique: nodes never compared

    def pop(self) -> Node:
        node = heappop(self._heap)[1]
        self.popped.append(node)
        return node

    def __len__(self) -> int:
        return len(self._heap)


def _add_scores(events: list[Event], frontier: PriorityFrontier) -> None:
    """Add ``g``, ``h`` and ``f`` to the pick_cell, dead_end and try events."""
    children = iter(frontier.pushed[1:])  # same order as the "try" events
    for event in events:
        if event["type"] == "try":
            node = next(children)
        elif event["type"] in ("pick_cell", "dead_end"):
            node = frontier.popped[event["nodes_expanded"] - 1]
        else:
            continue
        g, h = node.path_cost, frontier.values[node]
        event.update(g=g, h=h, f=g + h)


def informed_search(
    puzzle: Sequence[Sequence[int]],
    cell_strategy: Union[str, CellStrategy],
    node_limit: Optional[int],
    *,
    algorithm: str,
    use_g: bool,
    heuristic: Union[str, Heuristic],
    tie_breaker: bool,
    record_events: bool,
    use_visited: bool,
) -> tuple[Optional[Board], list[Event], dict[str, Any]]:
    """Run the shared loop with a priority frontier."""
    name, function = get_heuristic(heuristic)
    frontier = PriorityFrontier(function, use_g, tie_breaker)
    solution, events, stats = search(
        puzzle, frontier, cell_strategy, node_limit,
        algorithm=algorithm, record_events=record_events,
        use_visited=use_visited, step_cost=candidate_cost)
    _add_scores(events, frontier)
    stats["heuristic"] = name
    return solution, events, stats


def solve(
    puzzle: Sequence[Sequence[int]],
    cell_strategy: Union[str, CellStrategy] = "mrv",
    node_limit: Optional[int] = DEFAULT_NODE_LIMIT,
    *,
    heuristic: Union[str, Heuristic] = "h1",
    tie_breaker: bool = True,
    record_events: bool = True,
    use_visited: bool = False,
) -> tuple[Optional[Board], list[Event], dict[str, Any]]:
    """Solve ``puzzle`` with A*. Returns ``(solution_or_None, events, stats)``."""
    return informed_search(
        puzzle, cell_strategy, node_limit, algorithm="astar", use_g=True,
        heuristic=heuristic, tie_breaker=tie_breaker,
        record_events=record_events, use_visited=use_visited)
