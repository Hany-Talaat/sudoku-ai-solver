"""Path cost model (Phase 4).

The cost of a placement says how "risky" it was. A digit placed in a cell that
had ``k`` legal digits costs ``k``:

    * a forced move (k = 1) costs 1, the cheapest possible placement;
    * a risky move (k > 1) costs more, because the search had a choice there.

Every cost is at least 1 (a cell with 0 legal digits is a dead end and never
produces a child), so costs are non-negative, which UCS needs to be optimal.

The functions have the signature ``step_cost(choice, digit) -> float`` expected
by ``search_core.search``. ``choice`` is the ``CellChoice`` picked by the cell
strategy, so ``choice.candidates`` is exactly the set of legal digits k that
existed in the cell *before* the placement.
"""

from __future__ import annotations

from src.core.cell_strategy import CellChoice


def candidate_cost(choice: CellChoice, digit: int) -> int:
    """Phase 4 cost model: cost = number of legal digits in the chosen cell."""
    return len(choice.candidates)


def unit_cost(choice: CellChoice, digit: int) -> float:
    """Every placement costs 1 (the Phase 3 model, kept for comparisons)."""
    return 1.0


COST_MODELS = {
    "candidates": candidate_cost,
    "unit": unit_cost,
}
