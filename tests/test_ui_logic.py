"""Phase 7: interface logic that does not need a window."""
import threading
import time

import pytest

from src.puzzles.loader import load_puzzle
from src.search.registry import solve
from src.ui.mistake_view import DEAD, NONE, UNDO, MistakeLog, MistakeView, phase_at
from src.ui.stats_panel import compare_summary, fmt_time, stats_rows
from src.ui.tasks import TaskRunner
from src.viz.replay import Replay


def _dfs_run():
    puzzle = load_puzzle("medium_1")
    _, events, _ = solve("dfs", puzzle, "first_empty", 20_000)
    return puzzle, events


def test_mistake_phases_follow_the_events():
    _, events = _dfs_run()
    d = next(i for i, e in enumerate(events) if e["type"] == "dead_end")
    assert phase_at(events, d) == NONE            # the pick_cell before it
    assert phase_at(events, d + 1) == DEAD
    assert events[d + 1]["type"] == "backtrack" and phase_at(events, d + 2) == UNDO
    k = d + 1
    while events[k]["type"] == "backtrack":
        k += 1
    assert phase_at(events, k + 1) == NONE        # the search resumed
    assert phase_at(events, 0) == NONE and phase_at(events, 10 ** 9) == NONE


def test_backtracks_without_a_dead_end_are_not_a_mistake():
    events = [{"type": "place"}, {"type": "backtrack"}]
    assert phase_at(events, 2) == NONE


def test_mistake_log_counts_dead_ends_so_far():
    _, events = _dfs_run()
    log = MistakeLog(events)
    assert log.total == sum(e["type"] == "dead_end" for e in events) > 0
    first = log.dead_indices[0]
    assert log.count_through(first) == 0 and log.count_through(first + 1) == 1
    assert log.count_through(len(events)) == log.total


def test_banner_for_dead_end_and_undo():
    puzzle, events = _dfs_run()
    replay = Replay(puzzle, events)
    view = MistakeView()
    d = next(i for i, e in enumerate(events) if e["type"] == "dead_end")
    replay.jump(d + 1)
    assert "no legal digit" in view.banner(replay).text
    replay.jump(d + 2)
    assert "undoing" in view.banner(replay).text
    replay.jump(0)
    assert view.banner(replay) is None and view.banner(None) is None


def test_replay_lingers_on_a_dead_end_at_low_speed():
    puzzle, events = _dfs_run()
    replay = Replay(puzzle, events, speed=20)
    view = MistakeView()
    d = next(i for i, e in enumerate(events) if e["type"] == "dead_end")
    replay.jump(d)
    replay.play()
    view.tick(replay, 0.06)                      # lands on the dead_end event
    assert replay.index == d + 1
    for _ in range(10):                          # 0.5 s later it has not moved
        view.tick(replay, 0.05)
    assert replay.index == d + 1
    for _ in range(40):                          # after the dwell it continues
        view.tick(replay, 0.05)
    assert replay.index > d + 1


def test_no_dwell_at_high_speed():
    puzzle, events = _dfs_run()
    replay = Replay(puzzle, events, speed=500)
    replay.play()
    view = MistakeView()
    view.tick(replay, 0.05)
    assert view._hold == 0


def test_compare_summary_sentences():
    row = lambda s, st, n: {"strategy": s, "status": st, "nodes": n}
    assert "90% fewer" in compare_summary([row("first_empty", "solved", 452), row("mrv", "solved", 45)])
    assert "hit the node limit" in compare_summary(
        [row("first_empty", "limit_reached", 20000), row("mrv", "solved", 45)])
    assert "Neither" in compare_summary(
        [row("first_empty", "limit_reached", 1), row("mrv", "limit_reached", 1)])
    assert compare_summary([]) == ""


def test_stats_rows_idle_and_formats():
    rows = stats_rows(None, None, 0)
    assert len(rows) == 2 and all(len(r) == 5 for r in rows)
    assert fmt_time(0.0123) == "12.3 ms" and fmt_time(2.5) == "2.50 s"


def test_task_runner_latest_wins_synchronous():
    runner = TaskRunner(synchronous=True)
    runner.submit("solve", lambda: 1)
    runner.submit("solve", lambda: 2)
    got = runner.poll()
    assert [r.value for r in got] == [2]
    assert not runner.busy("solve")


def test_task_runner_background_thread_and_errors():
    runner = TaskRunner()
    gate = threading.Event()
    runner.submit("slow", lambda: (gate.wait(2), "late")[1])
    assert runner.busy("slow") and runner.poll() == []
    runner.cancel("slow")                         # the user chose a new puzzle
    assert not runner.busy("slow")
    gate.set()
    time.sleep(0.2)
    assert runner.poll() == []                    # the obsolete result was dropped
    def boom():
        raise ValueError("bad")
    runner.submit("x", boom)
    time.sleep(0.2)
    res = runner.poll()
    assert isinstance(res[0].error, ValueError)


# ---- parts that need pygame (skipped when it is not installed) --------------------

def test_solver_job_and_compare_job():
    pytest.importorskip("pygame")
    from src.ui.app import run_compare, run_reference, run_solver
    puzzle = load_puzzle("medium_1")
    out = run_solver(puzzle, "astar", "mrv", "h1", 5_000, 10)
    assert out["run"].status == "solved" and out["replay"].total == out["run"].total_events
    cmp = run_compare(puzzle, "dfs", None, 20_000)
    nodes = {r["strategy"]: r["nodes"] for r in cmp["rows"]}
    assert nodes["mrv"] < nodes["first_empty"]
    assert run_reference(puzzle) is not None


def test_limit_reached_is_reported_not_frozen():
    pytest.importorskip("pygame")
    from src.ui.app import run_solver
    out = run_solver(load_puzzle("hard_1"), "bfs", "first_empty", None, 200, 10)
    assert out["run"].status == "limit_reached"


def test_dropdown_and_button_clicks():
    pygame = pytest.importorskip("pygame")
    from src.ui.control_panel import Button, Dropdown
    from src.ui.geometry import Box
    picked, clicked = [], []
    dd = Dropdown(Box(0, 0, 100, 28), [("a", "A"), ("b", "B")], "a", picked.append)
    ev = pygame.event.Event
    assert dd.handle(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, 5))) and dd.open
    assert dd.handle(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=dd.option_box(1).center))
    assert picked == ["b"] and not dd.open
    btn = Button(Box(0, 0, 50, 30), "Go", lambda: clicked.append(1))
    btn.handle(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, 5)))
    btn.handle(ev(pygame.MOUSEBUTTONUP, button=1, pos=(5, 5)))
    assert clicked == [1]
    btn.enabled = False
    assert not btn.handle(ev(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, 5)))


def test_board_geometry_round_trip():
    pytest.importorskip("pygame")
    from src.ui.board_view import BoardView
    view = BoardView()
    for n in (4, 9):
        for cell in [(0, 0), (n - 1, n - 1), (n // 2, 1)]:
            assert view.cell_at(view.cell_box(cell, n).center, n) == cell
    assert view.cell_at((0, 0), 9) is None
