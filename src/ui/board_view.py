"""Draws the Sudoku board (Phase 7, task 3).

The view knows nothing about solvers or events. It draws a ``BoardRender``: the
digits, one status per cell (the meaning colors of ``src/viz/colors.py``),
optional pencil marks and a few highlights. ``app.py`` builds the render from
the replay (AI mode) or from the player's game (human mode).

Axis numbers are printed around the board so that "Cell (3,5)" in a message
can be found at a glance: row first, then column, both counted from 0.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Optional, Tuple

import pygame

from src.core.state import Board, Cell, box_size
from src.ui import theme
from src.ui.geometry import Box
from src.viz import colors

PLAYER = "player"        # a digit typed by the human (white cell, blue digit)

DIGIT_INK = {
    colors.GIVEN: colors.BLACK,
    colors.PLACED: colors.WHITE,
    colors.TRYING: colors.WHITE,
    colors.BACKTRACK: colors.WHITE,
    colors.CULPRIT: theme.INK,
    PLAYER: theme.PLAYER_INK,
}


@dataclass
class BoardRender:
    n: int
    digits: Board
    statuses: Dict[Cell, str] = field(default_factory=dict)      # default: empty
    transient: Dict[Cell, int] = field(default_factory=dict)     # digit shown in a blue/orange cell
    pencil: Optional[Dict[Cell, Tuple[int, ...]]] = None         # candidates of empty cells
    focus: Optional[Cell] = None                                 # cell whose candidates are emphasised
    selected: Optional[Cell] = None                              # human mode cursor
    tint: Dict[Cell, tuple] = field(default_factory=dict)        # soft background colors
    pulse: float = 0.0                                           # 0..1, drives the blinking


def lerp_color(a, b, t: float):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class BoardView:
    def __init__(self, origin=theme.BOARD_ORIGIN, side: int = theme.BOARD_SIDE) -> None:
        self.origin = origin
        self.side = side

    # -- geometry (pure) -------------------------------------------------
    def cell_size(self, n: int) -> int:
        return self.side // n

    def board_box(self, n: int) -> Box:
        side = self.cell_size(n) * n
        return Box(self.origin[0], self.origin[1], side, side)

    def cell_box(self, cell: Cell, n: int) -> Box:
        cs = self.cell_size(n)
        return Box(self.origin[0] + cell[1] * cs, self.origin[1] + cell[0] * cs, cs, cs)

    def cell_at(self, pos, n: int) -> Optional[Cell]:
        if not self.board_box(n).contains(pos):
            return None
        cs = self.cell_size(n)
        return ((pos[1] - self.origin[1]) // cs, (pos[0] - self.origin[0]) // cs)

    # -- drawing ---------------------------------------------------------
    def draw(self, surface, fonts: theme.Fonts, r: BoardRender) -> None:
        n, cs = r.n, self.cell_size(r.n)
        b = box_size(n)
        ox, oy = self.origin
        side = cs * n
        pygame.draw.rect(surface, colors.WHITE, (ox, oy, side, side))

        for row in range(n):
            for col in range(n):
                self._draw_cell(surface, fonts, r, (row, col), cs)

        # grid: thin lines everywhere, thick lines around boxes
        for i in range(n + 1):
            thick = i % b == 0
            color = theme.GRID_THICK if thick else theme.GRID_THIN
            w = 3 if thick else 1
            pygame.draw.line(surface, color, (ox + i * cs, oy), (ox + i * cs, oy + side), w)
            pygame.draw.line(surface, color, (ox, oy + i * cs), (ox + side, oy + i * cs), w)

        # outlines go on top of the grid so they are never hidden by it
        for row in range(n):
            for col in range(n):
                cell = (row, col)
                status = r.statuses.get(cell, colors.EMPTY)
                box = self.cell_box(cell, n)
                outline = colors.OUTLINE.get(status)
                if outline is not None:
                    width = 4 + (int(r.pulse * 2) if status == colors.CHOSEN else 0)
                    pygame.draw.rect(surface, outline, box.shrink(1), width=width)
                if r.selected == cell:
                    pygame.draw.rect(surface, colors.BLUE, box.shrink(1), width=4)

        self._draw_axes(surface, fonts, n, cs)

    def _draw_cell(self, surface, fonts, r: BoardRender, cell: Cell, cs: int) -> None:
        n = r.n
        status = r.statuses.get(cell, colors.EMPTY)
        box = self.cell_box(cell, n)
        if status == PLAYER:
            fill = colors.WHITE
        else:
            fill = colors.FILL[status]
        if cell in r.tint and status in (colors.EMPTY, colors.GIVEN, PLAYER):
            fill = r.tint[cell]
        if status == colors.DEAD:
            fill = lerp_color(colors.RED, (255, 170, 160), 0.6 * r.pulse)
        pygame.draw.rect(surface, fill, box)

        digit = 0 if status == colors.DEAD else (r.transient.get(cell) or r.digits[cell[0]][cell[1]])
        if digit:
            ink = DIGIT_INK.get(status, theme.INK)
            font = fonts.get(int(cs * 0.8), bold=status in (colors.GIVEN, colors.PLACED, PLAYER))
            img = font.render(str(digit), True, ink)
            surface.blit(img, img.get_rect(center=box.center))
        elif r.pencil is not None and status not in (colors.DEAD, colors.TRYING, colors.BACKTRACK):
            self._draw_pencil(surface, fonts, r, cell, box, cs)

    def _draw_pencil(self, surface, fonts, r: BoardRender, cell: Cell, box: Box, cs: int) -> None:
        marks = r.pencil.get(cell, ()) if r.pencil else ()
        if not marks:
            return
        b = box_size(r.n)
        sub = cs / b
        emphasised = r.focus == cell
        font = fonts.get(max(14, int(sub * (0.78 if emphasised else 0.62))), bold=emphasised)
        ink = theme.INK if emphasised else theme.MUTED
        for d in marks:
            rr, cc = divmod(d - 1, b)
            center = (int(box.x + (cc + 0.5) * sub), int(box.y + (rr + 0.5) * sub))
            img = font.render(str(d), True, ink)
            surface.blit(img, img.get_rect(center=center))

    def _draw_axes(self, surface, fonts, n: int, cs: int) -> None:
        font = fonts.tiny()
        ox, oy = self.origin
        for i in range(n):
            img = font.render(str(i), True, theme.MUTED)
            surface.blit(img, img.get_rect(center=(ox + i * cs + cs // 2, oy - 8)))
            surface.blit(img, img.get_rect(center=(ox - 11, oy + i * cs + cs // 2)))
