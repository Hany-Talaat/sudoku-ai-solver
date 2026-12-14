"""Look and feel of the interface (Phase 7).

The *meaning* colors (blue = trying, green = placed, red = conflict, orange =
backtracking, yellow = chosen cell) live in ``src/viz/colors.py`` and are not
repeated here. This file only holds the neutral colors of the window itself,
the window layout and the fonts.

Drop a ``font.ttf`` into ``src/ui/assets/`` to replace the default font (for
example before recording the demo video).
"""
from __future__ import annotations

from pathlib import Path

from src.ui.geometry import Box

ASSETS_DIR = Path(__file__).parent / "assets"

# --- window layout (logical pixels; the window scales to fit the screen) ----
WINDOW = (1180, 760)
BOARD_ORIGIN = (44, 46)
BOARD_SIDE = 540                       # 9 cells of 60 px, or 4 cells of 135 px
HEADER_BOX = Box(44, 4, BOARD_SIDE, 26)
MESSAGE_BOX = Box(30, 600, 1120, 40)
STATS_BOX = Box(30, 648, 780, 100)
LEGEND_BOX = Box(826, 648, 324, 100)
PANEL_X = 650                          # left edge of the control panel
PANEL_W = 500

# --- neutral colors ---------------------------------------------------------
BG = (244, 246, 249)
CARD = (255, 255, 255)
INK = (30, 34, 40)
MUTED = (106, 114, 128)
LINE = (208, 213, 221)
GRID_THIN = (190, 196, 206)
GRID_THICK = (40, 44, 52)
BUTTON = (233, 237, 243)
BUTTON_HOVER = (219, 226, 236)
BUTTON_DOWN = (200, 210, 224)
BUTTON_OFF = (240, 242, 245)
TEXT_OFF = (160, 166, 176)
PRIMARY = (66, 133, 244)
PRIMARY_HOVER = (52, 116, 224)
SELECT_TINT = (226, 236, 252)
PEER_TINT = (240, 244, 252)
ERROR_TINT = (253, 226, 224)
PLAYER_INK = (30, 90, 200)
STOP = (64, 72, 88)                    # "stopped: limit reached" banner


class Fonts:
    """Font cache. Call ``Fonts().get(size)`` after ``pygame.init()``."""

    def __init__(self) -> None:
        self._cache: dict = {}
        custom = ASSETS_DIR / "font.ttf"
        self._path = str(custom) if custom.exists() else None

    def get(self, size: int, bold: bool = False):
        import pygame
        key = (size, bold)
        if key not in self._cache:
            font = pygame.font.Font(self._path, size)
            font.set_bold(bold)
            self._cache[key] = font
        return self._cache[key]

    # named roles keep sizes consistent across the whole UI
    def tiny(self):
        return self.get(17)

    def small(self):
        return self.get(20)

    def body(self):
        return self.get(23)

    def bold(self):
        return self.get(23, True)

    def title(self):
        return self.get(28, True)


def fit_text(font, text: str, max_width: int) -> str:
    """Shorten ``text`` with '...' so it fits in ``max_width`` pixels."""
    if font.size(text)[0] <= max_width:
        return text
    while text and font.size(text + "...")[0] > max_width:
        text = text[:-1]
    return text + "..."
