# Replace the existing format_board() in src/core/state.py with this version.
# Only one line changed: the separator length. The old formula (2 * n + b - 1)
# was correct for 4x4 boards only; this one is correct for 4x4 and 9x9.

def format_board(board: Board) -> str:
    """Human-readable text drawing of a board, for debugging and logs."""
    n = size(board)
    b = box_size(n)
    lines = []
    for r, row in enumerate(board):
        if r > 0 and r % b == 0:
            lines.append("-" * (2 * n + 2 * (n // b) - 3))
        parts = []
        for c, v in enumerate(row):
            if c > 0 and c % b == 0:
                parts.append("|")
            parts.append("." if v == EMPTY else str(v))
        lines.append(" ".join(parts))
    return "\n".join(lines)
