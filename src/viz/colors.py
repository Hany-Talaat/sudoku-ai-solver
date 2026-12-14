"""Fixed color code for the whole project (guide, section 7.1).

Every cell has exactly one status; the UI maps a status to RGB with
``color_for()``. Nothing here imports pygame, so it can be tested anywhere.
"""

# --- cell statuses -------------------------------------------------------
GIVEN = "given"          # digit that came with the puzzle
EMPTY = "empty"
CHOSEN = "chosen"        # cell just picked by the cell strategy (yellow outline)
TRYING = "trying"        # digit being tried (blue)
PLACED = "placed"        # digit placed and still valid (green)
DEAD = "dead"            # empty cell with no legal digit (red)
CULPRIT = "culprit"      # placed cells that block the dead cell (outlined)
BACKTRACK = "backtrack"  # cell being cleared (orange)

# --- RGB values ----------------------------------------------------------
BLUE = (66, 133, 244)
GREEN = (52, 168, 83)
RED = (234, 67, 53)
ORANGE = (251, 140, 0)
YELLOW = (251, 214, 0)
WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
GRAY = (235, 235, 235)

# fill color of the cell background
FILL = {
    GIVEN: GRAY,
    EMPTY: WHITE,
    CHOSEN: WHITE,
    TRYING: BLUE,
    PLACED: GREEN,
    DEAD: RED,
    CULPRIT: WHITE,
    BACKTRACK: ORANGE,
}

# outline color of the cell border (None = normal border)
OUTLINE = {
    CHOSEN: YELLOW,
    CULPRIT: RED,
}

# When one cell qualifies for several statuses, the first one in this list wins.
PRIORITY = [DEAD, BACKTRACK, TRYING, CULPRIT, CHOSEN, PLACED, GIVEN, EMPTY]


def color_for(status: str):
    """Return ``(fill_rgb, outline_rgb_or_None)`` for a cell status."""
    if status not in FILL:
        raise ValueError(f"unknown cell status: {status!r}")
    return FILL[status], OUTLINE.get(status)
