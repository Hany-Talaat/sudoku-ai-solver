"""Search node (Phase 3).

A ``Node`` is one vertex of the search tree: a board plus the bookkeeping the
search needs (who created it, with which action, how deep, how expensive).
Boards are the immutable tuples from ``src.core.state``, so a node can never be
corrupted by another branch of the search.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from src.core.state import Action, Board


@dataclass(slots=True, eq=False)
class Node:
    """One node of the search tree.

    Attributes:
        state:     the board at this node (immutable tuple of tuples).
        parent:    the node this one was expanded from (``None`` for the root).
        action:    ``(row, col, digit)`` that led from the parent to this node
                   (``None`` for the root).
        depth:     number of placements from the root (root has depth 0).
        path_cost: total cost g(n) from the root. Phase 3 uses unit cost per
                   placement; Phase 4 plugs in the "k legal digits" cost.

    ``eq=False`` keeps identity comparison: two nodes holding the same board
    reached by different paths are still different nodes.
    """

    state: Board
    parent: Optional["Node"] = None
    action: Optional[Action] = None
    depth: int = 0
    path_cost: float = 0

    def child(self, state: Board, action: Action, step_cost: float = 1) -> "Node":
        """Create a child node reached from this node by ``action``."""
        return Node(
            state=state,
            parent=self,
            action=action,
            depth=self.depth + 1,
            path_cost=self.path_cost + step_cost,
        )

    def path(self) -> list["Node"]:
        """Nodes from the root down to this node (inclusive)."""
        nodes: list[Node] = []
        node: Optional[Node] = self
        while node is not None:
            nodes.append(node)
            node = node.parent
        nodes.reverse()
        return nodes

    def actions(self) -> list[Action]:
        """The placements ``(r, c, d)`` that lead from the root to this node."""
        return [n.action for n in self.path() if n.action is not None]
