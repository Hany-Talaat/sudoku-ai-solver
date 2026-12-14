"""One dictionary of all algorithms, so the interface can build its dropdowns.

Usage::

    from src.search.registry import ALGORITHMS, solve
    solution, events, stats = solve("astar", puzzle, "mrv", 200_000, heuristic="h1")

Adding an algorithm takes one line in ``_SPECS``.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib import import_module
from importlib.util import find_spec
from typing import Any, Callable, Optional

from src.core.cell_strategy import STRATEGIES
from src.search.heuristics import HEURISTICS


@dataclass(frozen=True)
class Algorithm:
    """What the interface needs to know about one algorithm."""

    label: str
    solve: Callable[..., Any]
    default_heuristic: Optional[str] = None  # None: takes no heuristic

    @property
    def uses_heuristic(self) -> bool:
        return self.default_heuristic is not None


_SPECS = (
    # key       label     default heuristic
    ("bfs",    "BFS",    None),
    ("dfs",    "DFS",    None),
    ("ucs",    "UCS",    None),
    ("greedy", "Greedy", "h2"),
    ("astar",  "A*",     "h1"),
)

# A module that is not in the repository yet (for example ucs) is skipped.
ALGORITHMS: dict[str, Algorithm] = {
    key: Algorithm(label, import_module(f"src.search.{key}").solve, default)
    for key, label, default in _SPECS
    if find_spec(f"src.search.{key}") is not None
}

CELL_STRATEGY_NAMES = tuple(STRATEGIES)
HEURISTIC_NAMES = tuple(HEURISTICS)


def solve(name: str, puzzle, cell_strategy="mrv", node_limit=200_000,
          *, heuristic: Optional[str] = None, **options):
    """Run algorithm ``name``. ``heuristic`` is ignored if it takes none."""
    try:
        algorithm = ALGORITHMS[name]
    except KeyError:
        raise ValueError(f"unknown algorithm {name!r}; choose one of {sorted(ALGORITHMS)}") from None
    if algorithm.uses_heuristic:
        options["heuristic"] = heuristic or algorithm.default_heuristic
    return algorithm.solve(puzzle, cell_strategy, node_limit, **options)
