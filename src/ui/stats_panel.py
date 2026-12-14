"""Statistics panel, legend and the strategy-comparison card (Phase 7).

``stats_rows`` / ``human_rows`` / ``compare_summary`` build plain text and are
unit-tested; the ``draw_*`` functions only paint that text.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from src.ui import theme
from src.ui.geometry import Box
from src.viz import colors

Row = List[Tuple[str, str]]


@dataclass
class RunInfo:
    """What the solver reported for the run being replayed."""
    algorithm: str                   # label, e.g. "A*"
    strategy: str                    # "first_empty" / "mrv"
    heuristic: Optional[str]         # "h1" or None
    status: str                      # solved / no_solution / limit_reached
    solve_time: float
    nodes_expanded: int
    nodes_generated: int
    max_frontier: int
    max_depth: int
    path_cost: Optional[float]
    total_events: int
    total_dead_ends: int
    empties: int
    node_limit: Optional[int] = None


STATUS_TEXT = {"solved": "Solved", "no_solution": "No solution",
               "limit_reached": "Limit reached"}


def fmt_int(n) -> str:
    return f"{int(n):,}"


def fmt_time(seconds: float) -> str:
    if seconds < 1.0:
        return f"{seconds * 1000:.1f} ms"
    return f"{seconds:.2f} s"


def strategy_label(name: str) -> str:
    return {"first_empty": "first-empty", "mrv": "MRV"}.get(name, name)


def stats_rows(run: Optional[RunInfo], state, dead_so_far: int,
               solving: bool = False, at_end: bool = True) -> List[Row]:
    """Two rows of five (label, value) pairs for the AI mode."""
    if run is None:
        status = "Solving..." if solving else "Ready"
        dash = "-"
        return [
            [("Algorithm", dash), ("Status", status), ("Nodes expanded", dash),
             ("Frontier size", dash), ("Depth", dash)],
            [("Solver time", dash), ("Mistakes", dash), ("Max frontier", dash),
             ("Nodes generated", dash), ("Cost g / h", dash)],
        ]
    name = f"{run.algorithm} + {strategy_label(run.strategy)}"
    if run.heuristic:
        name = f"{run.algorithm} ({run.heuristic}) + {strategy_label(run.strategy)}"
    g = "-" if state.g is None else f"{state.g:g}"
    h = "-" if state.h is None else f"{state.h:g}"
    return [
        [("Algorithm", name), ("Status", STATUS_TEXT.get(run.status, run.status) if at_end else "Replaying"),
         ("Nodes expanded", f"{fmt_int(state.nodes_expanded)} / {fmt_int(run.nodes_expanded)}"),
         ("Frontier size", fmt_int(state.frontier_size)),
         ("Depth", f"{state.depth} / {run.empties}")],
        [("Solver time", fmt_time(run.solve_time)),
         ("Mistakes", f"{dead_so_far} / {run.total_dead_ends}"),
         ("Max frontier", fmt_int(run.max_frontier)),
         ("Nodes generated", fmt_int(run.nodes_generated)),
         ("Cost g / h", f"{g} / {h}")],
    ]


def human_rows(game, elapsed: float) -> List[Row]:
    secs = int(elapsed)
    return [
        [("Mode", "You play"), ("Status", "Solved" if game.is_solved else "In progress"),
         ("Cells filled", f"{game.filled} / {game.total_cells}"),
         ("Mistakes", fmt_int(game.rejected)), ("Hints used", fmt_int(game.hints_used))],
        [("Time", f"{secs // 60}:{secs % 60:02d}"), ("", ""), ("", ""), ("", ""), ("", "")],
    ]


def compare_summary(rows: Sequence[Dict[str, Any]]) -> str:
    """One sentence under the bars. ``rows``: dicts with strategy, status, nodes."""
    by = {r["strategy"]: r for r in rows}
    fe, mr = by.get("first_empty"), by.get("mrv")
    if not fe or not mr:
        return ""
    if fe["status"] == "limit_reached" and mr["status"] == "solved":
        return "MRV solved it; first-empty hit the node limit."
    if fe["status"] == "solved" and mr["status"] == "limit_reached":
        return "First-empty solved it; MRV hit the node limit."
    if fe["status"] != "solved" or mr["status"] != "solved":
        return "Neither strategy finished within the node limit."
    a, b = fe["nodes"], mr["nodes"]
    if a == b:
        return "Both strategies expanded the same number of nodes."
    better, worse, name = (mr, fe, "MRV") if b < a else (fe, mr, "First-empty")
    pct = round(100 * (1 - better["nodes"] / worse["nodes"]))
    return f"{name} expanded {pct}% fewer nodes ({fmt_int(better['nodes'])} vs {fmt_int(worse['nodes'])})."


# --------------------------------------------------------------------------- #
# drawing
# --------------------------------------------------------------------------- #

def _card(surface, box: Box) -> None:
    import pygame
    pygame.draw.rect(surface, theme.CARD, box, border_radius=10)
    pygame.draw.rect(surface, theme.LINE, box, width=1, border_radius=10)


def draw_stats(surface, fonts, box: Box, rows: Sequence[Row]) -> None:
    _card(surface, box)
    cols = 5
    col_w = (box.w - 24) // cols
    for r, row in enumerate(rows):
        for c, (label, value) in enumerate(row):
            if not label:
                continue
            x = box.x + 14 + c * col_w
            y = box.y + 10 + r * 46
            surface.blit(fonts.tiny().render(label, True, theme.MUTED), (x, y))
            text = theme.fit_text(fonts.bold(), value, col_w - 10)
            surface.blit(fonts.bold().render(text, True, theme.INK), (x, y + 18))


def draw_legend(surface, fonts, box: Box) -> None:
    import pygame
    _card(surface, box)
    items = [
        ("Trying a digit", colors.BLUE, None), ("Placed, valid", colors.GREEN, None),
        ("Conflict / dead end", colors.RED, None), ("Backtracking", colors.ORANGE, None),
        ("Cell just chosen", colors.WHITE, colors.YELLOW), ("Given clue", colors.GRAY, None),
    ]
    for i, (label, fill, outline) in enumerate(items):
        col, row = divmod(i, 3)
        x = box.x + 14 + col * 156
        y = box.y + 12 + row * 28
        sw = (x, y, 20, 20)
        pygame.draw.rect(surface, fill, sw, border_radius=4)
        pygame.draw.rect(surface, outline or theme.LINE, sw, width=3 if outline else 1,
                         border_radius=4)
        surface.blit(fonts.tiny().render(label, True, theme.INK), (x + 26, y + 2))


def draw_compare_card(surface, fonts, box: Box, result: Optional[Dict[str, Any]],
                      busy: bool = False) -> None:
    """Bars of nodes expanded: first-empty versus MRV, side by side."""
    import pygame
    _card(surface, box)
    title = "Starting point: first-empty vs MRV"
    surface.blit(fonts.tiny().render(title, True, theme.MUTED), (box.x + 12, box.y + 8))
    if busy:
        surface.blit(fonts.body().render("Comparing...", True, theme.INK), (box.x + 12, box.y + 34))
        return
    if not result:
        msg = "Press 'Compare strategies' to run both with the chosen algorithm."
        surface.blit(fonts.tiny().render(msg, True, theme.MUTED), (box.x + 12, box.y + 38))
        return
    rows = result["rows"]
    biggest = max(1, max(r["nodes"] for r in rows))
    bar_x = box.x + 118
    bar_max = box.w - 118 - 150
    for i, r in enumerate(rows):
        y = box.y + 30 + i * 24
        surface.blit(fonts.small().render(strategy_label(r["strategy"]), True, theme.INK),
                     (box.x + 12, y))
        w = max(3, int(bar_max * r["nodes"] / biggest))
        color = colors.ORANGE if r["status"] == "limit_reached" else colors.BLUE
        pygame.draw.rect(surface, color, (bar_x, y + 2, w, 16), border_radius=4)
        label = fmt_int(r["nodes"]) + (" (limit)" if r["status"] == "limit_reached" else "")
        surface.blit(fonts.small().render(label, True, theme.INK), (bar_x + w + 8, y))
    note = theme.fit_text(fonts.tiny(), compare_summary(rows), box.w - 24)
    surface.blit(fonts.tiny().render(note, True, theme.MUTED), (box.x + 12, box.bottom - 22))
