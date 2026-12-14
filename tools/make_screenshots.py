"""Write the Phase 7 screenshots to docs/screenshots/ without opening a window.

    python tools/make_screenshots.py

Uses SDL's dummy video driver, so it also works on a machine with no display.
Every picture is a real frame of the real application, taken at the moment the
filename says. Re-run it after any UI change and the screenshots stay honest.
"""
import os
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.ui.app import App                      # noqa: E402
from src.ui.mistake_view import phase_at         # noqa: E402

OUT = ROOT / "docs" / "screenshots"


def first_index(events, kind, start=0):
    return next(i for i in range(start, len(events)) if events[i]["type"] == kind)


def run(app, algorithm, strategy, puzzle, limit=20_000):
    app.panel.dropdowns["algorithm"].value = algorithm
    app.on_algorithm(algorithm)
    app.on_strategy(strategy)
    app.limit = limit
    app.load_puzzle(puzzle)
    app.solve()
    app.update(0.0)                      # collects the finished run
    app.replay.pause()


def shot(app, name, index=None):
    if index is not None and app.replay:
        app.replay.jump(index)
    app.save_screenshot(str(OUT / name))
    print("wrote", name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    app = App(synchronous=True)
    app.update(0.0)
    shot(app, "01_start.png")

    # DFS + first-empty on a medium puzzle: has dead ends to show
    run(app, "dfs", "first_empty", "medium_1")
    ev = app.replay.events
    pick = first_index(ev, "pick_cell")
    shot(app, "02_cell_chosen_first_empty.png", pick + 1)
    shot(app, "03_trying_digit.png", first_index(ev, "try") + 1)
    dead = first_index(ev, "dead_end")
    shot(app, "04_dead_end_culprits.png", dead + 1)
    shot(app, "05_backtracking_orange.png", dead + 2)
    app.pencil_on = True
    shot(app, "06_pencil_marks.png", pick + 1)
    app.pencil_on = False
    shot(app, "07_solved.png", len(ev))

    # MRV: the same puzzle, far fewer nodes
    app.on_strategy("mrv")
    app.panel.dropdowns["strategy"].value = "mrv"
    app.solve(); app.update(0.0); app.replay.pause()
    ev = app.replay.events
    shot(app, "08_mrv_chosen_cell.png", first_index(ev, "pick_cell") + 1)

    app.compare(); app.update(0.0)
    shot(app, "09_compare_strategies.png")

    # BFS with a small limit: stops instead of freezing
    run(app, "bfs", "first_empty", "hard_1", limit=1_000)
    shot(app, "10_limit_reached.png", len(app.replay.events))

    # human mode: a wrong digit is explained
    app.toggle_human()
    g = app.human
    cell = next((r, c) for r in range(9) for c in range(9) if not g.puzzle[r][c]
                and any(d not in __import__("src.core.state", fromlist=["x"]).legal_digits(g.puzzle, r, c)
                        for d in range(1, 10)))
    from src.core.state import legal_digits
    bad = next(d for d in range(1, 10) if d not in legal_digits(g.puzzle, *cell))
    g.select(cell)
    g.place(bad)
    shot(app, "11_human_wrong_digit.png")
    g.hint()
    shot(app, "12_human_hint.png")
    app.toggle_human()

    # 4x4 board
    app.on_size("4")
    run(app, "astar", "mrv", "4x4_1")
    shot(app, "13_board_4x4.png", len(app.replay.events))


if __name__ == "__main__":
    main()
