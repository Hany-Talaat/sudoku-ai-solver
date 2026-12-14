"""Shared search engine for BFS and DFS (Phase 3).

One loop serves every uninformed strategy. Only the *frontier* differs:

    BFS -> ``FifoFrontier`` (deque, first in first out)
    DFS -> ``LifoFrontier`` (list as stack, last in first out)

UCS, Greedy and A* (Phases 4 and 5) only need a new frontier class that
orders nodes by priority, plus a ``step_cost`` function; this loop is reused.

The loop (graph search with the goal test at pop time)::

    push root
    while frontier is not empty:
        node = pop
        if goal(node):            -> solved
        if limit reached:         -> limit_reached
        choose a cell with the cell strategy
        no legal digit?           -> dead end, emit event, continue
        one child per legal digit -> push all children

Public interface of every algorithm built on this engine::

    solve(puzzle, cell_strategy, node_limit) -> (solution_or_None, events, stats)

The search never imports pygame or any UI code. It only *emits events*, plain
dictionaries that a later phase replays on screen.

Event format (all events are dicts)
-----------------------------------
Every event has ``type``, ``frontier_size`` and ``nodes_expanded``, plus:

    ================  =====================================================
    type              extra fields
    ================  =====================================================
    ``pick_cell``     ``cell`` (r, c), ``candidates`` [digits], ``strategy``
    ``try``           ``cell``, ``digit``, ``depth``  (a child was generated)
    ``place``         ``cell``, ``digit``, ``depth``  (search moved onto it)
    ``dead_end``      ``cell``, ``reason``, ``culprits`` [(r, c), ...]
    ``backtrack``     ``cell``, ``digit``, ``to_depth`` (placement undone)
    ``goal``          (none)
    ================  =====================================================

``place`` and ``backtrack`` describe how the *displayed board* moves from the
previously expanded node to the next one popped: the search backtracks to the
common ancestor, then places the digits down to the new node. For DFS this is
usually one backtrack and one place; for BFS it jumps between branches.
Stepping through the events in order always reproduces the board of the node
being worked on. Phase 6 may wrap these dicts in builder functions; the field
names are meant to stay the same.

Statistics (``stats`` dict)
---------------------------
    ================  =====================================================
    ``status``        ``"solved"``, ``"no_solution"`` or ``"limit_reached"``
    ``algorithm``     ``"bfs"``, ``"dfs"``, ...
    ``strategy``      name of the cell strategy
    ``nodes_expanded``  nodes popped and expanded (the goal node is not counted)
    ``nodes_generated`` nodes created, root included
    ``max_frontier``  largest frontier size seen
    ``max_depth``     deepest node generated
    ``time``          seconds, from ``time.perf_counter()``
    ``path_cost``     cost of the solution (``None`` if not solved)
    ``path``          solution as a list of ``(r, c, d)`` actions (``[]`` if none)
    ``duplicates_skipped``  children dropped by the visited set (0 if unused)
    ================  =====================================================
"""

from __future__ import annotations

from collections import deque
from time import perf_counter
from typing import Any, Callable, Iterable, Optional, Protocol, Sequence, Union

from src.core.cell_strategy import CellChoice, CellStrategy, get_strategy
from src.core.node import Node
from src.core.state import (
    Board,
    Cell,
    apply,
    is_consistent,
    is_goal,
    make_board,
    peers,
    size,
)

STATUS_SOLVED = "solved"
STATUS_NO_SOLUTION = "no_solution"
STATUS_LIMIT_REACHED = "limit_reached"

#: Used when the caller does not pass a limit. ``None`` means "no limit".
DEFAULT_NODE_LIMIT = 200_000

Event = dict[str, Any]
StepCost = Callable[[CellChoice, int], float]


def unit_cost(choice: CellChoice, digit: int) -> float:
    """Phase 3 cost model: every placement costs 1 (Phase 4 adds ``cost.py``)."""
    return 1


# --------------------------------------------------------------------------- #
# Frontiers
# --------------------------------------------------------------------------- #

class Frontier(Protocol):
    """What the search loop needs from a frontier."""

    def extend(self, nodes: Sequence[Node]) -> None: ...
    def pop(self) -> Node: ...
    def __len__(self) -> int: ...


class FifoFrontier:
    """Queue (``collections.deque``): the oldest node leaves first. Used by BFS."""

    def __init__(self) -> None:
        self._items: deque[Node] = deque()

    def extend(self, nodes: Sequence[Node]) -> None:
        self._items.extend(nodes)

    def pop(self) -> Node:
        return self._items.popleft()

    def __len__(self) -> int:
        return len(self._items)


class LifoFrontier:
    """Stack (``list``): the newest node leaves first. Used by DFS.

    ``extend`` receives children in increasing digit order and pushes them in
    *reverse*, so the first child (smallest digit) is on top and is explored
    first. This makes DFS order deterministic and documented.
    """

    def __init__(self) -> None:
        self._items: list[Node] = []

    def extend(self, nodes: Sequence[Node]) -> None:
        self._items.extend(reversed(nodes))

    def pop(self) -> Node:
        return self._items.pop()

    def __len__(self) -> int:
        return len(self._items)


# --------------------------------------------------------------------------- #
# Events
# --------------------------------------------------------------------------- #

def find_culprits(board: Board, cell: Cell) -> list[Cell]:
    """Placed cells that block ``cell``: one peer per digit that removes it.

    For a dead-end cell every digit 1..N appears among its peers; for each
    digit the first peer (row-major) holding it is reported.
    """
    n = size(board)
    holders = sorted(peers(cell[0], cell[1], n))
    culprits: list[Cell] = []
    for digit in range(1, n + 1):
        for r, c in holders:
            if board[r][c] == digit:
                culprits.append((r, c))
                break
    return culprits


class EventLog:
    """Collects events. With ``enabled=False`` every method is a no-op."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.events: list[Event] = []
        self._current: Optional[Node] = None

    def emit(self, type_: str, frontier_size: int, expanded: int, **fields: Any) -> None:
        if self.enabled:
            self.events.append(
                {"type": type_, "frontier_size": frontier_size,
                 "nodes_expanded": expanded, **fields}
            )

    def move_to(self, node: Node, frontier_size: int, expanded: int) -> None:
        """Emit the backtrack/place events that move the board to ``node``."""
        if not self.enabled:
            return
        old_path = self._current.path() if self._current else []
        new_path = node.path()
        common = 0
        while (common < min(len(old_path), len(new_path))
               and old_path[common] is new_path[common]):
            common += 1
        for n in reversed(old_path[common:]):
            if n.action is not None:
                r, c, d = n.action
                self.emit("backtrack", frontier_size, expanded,
                          cell=(r, c), digit=d, to_depth=n.depth - 1)
        for n in new_path[common:]:
            if n.action is not None:
                r, c, d = n.action
                self.emit("place", frontier_size, expanded,
                          cell=(r, c), digit=d, depth=n.depth)
        self._current = node


# --------------------------------------------------------------------------- #
# The engine
# --------------------------------------------------------------------------- #

def search(
    puzzle: Sequence[Sequence[int]],
    frontier: Frontier,
    cell_strategy: Union[str, CellStrategy] = "mrv",
    node_limit: Optional[int] = DEFAULT_NODE_LIMIT,
    *,
    algorithm: str = "search",
    record_events: bool = True,
    use_visited: bool = False,
    step_cost: StepCost = unit_cost,
) -> tuple[Optional[Board], list[Event], dict[str, Any]]:
    """Run the shared search loop with the given (empty) ``frontier``.

    Args:
        puzzle: the puzzle; never modified (boards are immutable).
        frontier: ``FifoFrontier`` for BFS, ``LifoFrontier`` for DFS, ...
        cell_strategy: ``"first_empty"``, ``"mrv"`` or a strategy function.
        node_limit: maximum number of nodes to expand; ``None`` = unlimited.
        algorithm: label stored in ``stats["algorithm"]``.
        record_events: set ``False`` to skip building events (benchmarks).
        use_visited: if ``True``, never generate the same board twice. Costs
            memory (every generated board is kept) but can prune duplicate
            states reached by different cell orders.
        step_cost: ``step_cost(choice, digit)`` -> cost of one placement.

    Returns:
        ``(solution_or_None, events, stats)``; see the module docstring.
    """
    if node_limit is not None and node_limit < 0:
        raise ValueError("node_limit must be >= 0 or None")
    start = perf_counter()
    strategy_name, strategy = get_strategy(cell_strategy)
    board = make_board(puzzle)

    log = EventLog(record_events)
    expanded = generated = max_frontier = max_depth = duplicates = 0
    status = STATUS_NO_SOLUTION
    goal_node: Optional[Node] = None

    # A puzzle whose clues already break the rules has no solution.
    if is_consistent(board):
        root = Node(board)
        frontier.extend([root])
        generated, max_frontier = 1, 1
        visited: Optional[set[Board]] = {board} if use_visited else None

        while len(frontier) > 0:
            node = frontier.pop()
            log.move_to(node, len(frontier), expanded)

            if is_goal(node.state):
                log.emit("goal", len(frontier), expanded)
                status, goal_node = STATUS_SOLVED, node
                break
            if node_limit is not None and expanded >= node_limit:
                status = STATUS_LIMIT_REACHED
                break

            expanded += 1
            choice = strategy(node.state)
            if choice is None:  # full but invalid board: cannot be expanded
                continue
            r, c = choice.cell
            log.emit("pick_cell", len(frontier), expanded, cell=choice.cell,
                     candidates=list(choice.candidates), strategy=strategy_name)

            if choice.is_dead_end:
                log.emit("dead_end", len(frontier), expanded, cell=choice.cell,
                         reason=f"cell ({r}, {c}) has no legal digit",
                         culprits=find_culprits(node.state, choice.cell))
                continue

            children: list[Node] = []
            for digit in choice.candidates:
                child_state = apply(node.state, (r, c, digit))
                if visited is not None:
                    if child_state in visited:
                        duplicates += 1
                        continue
                    visited.add(child_state)
                child = node.child(child_state, (r, c, digit),
                                   step_cost(choice, digit))
                children.append(child)
                log.emit("try", len(frontier), expanded,
                         cell=choice.cell, digit=digit, depth=child.depth)
            generated += len(children)
            if children:
                max_depth = max(max_depth, node.depth + 1)
                frontier.extend(children)
                max_frontier = max(max_frontier, len(frontier))

    stats: dict[str, Any] = {
        "status": status,
        "algorithm": algorithm,
        "strategy": strategy_name,
        "nodes_expanded": expanded,
        "nodes_generated": generated,
        "max_frontier": max_frontier,
        "max_depth": max_depth,
        "time": perf_counter() - start,
        "path_cost": goal_node.path_cost if goal_node else None,
        "path": goal_node.actions() if goal_node else [],
        "duplicates_skipped": duplicates,
    }
    return (goal_node.state if goal_node else None), log.events, stats
