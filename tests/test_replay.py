"""Tests for Phase 6: colors and the replay controller.

They replay events from the real solvers (BFS, DFS, and Greedy/A* when
src/core/cost.py is present), so the replay is checked against the real
event format and not a copy of it.
"""
import copy

import pytest

from src.core.state import is_consistent, is_goal
from src.puzzles.loader import load_puzzle
from src.search import bfs, dfs
from src.viz import colors
from src.viz.replay import (
    CHECKPOINT_EVERY,
    Replay,
    load_run,
    pick_message,
    save_run,
)

IDS_4X4 = [f"4x4_{i}" for i in range(1, 6)]
STRATEGIES = ["first_empty", "mrv"]


def run(module, puzzle_id, strategy="mrv", limit=20_000):
    puzzle = load_puzzle(puzzle_id)
    solution, events, stats = module.solve(puzzle, strategy, limit)
    return puzzle, solution, events, stats


# --- the replay reaches the real solution --------------------------------
@pytest.mark.parametrize("module", [bfs, dfs])
@pytest.mark.parametrize("strategy", STRATEGIES)
@pytest.mark.parametrize("pid", IDS_4X4)
def test_replay_ends_on_solved_board(module, strategy, pid):
    puzzle, solution, events, _ = run(module, pid, strategy)
    rp = Replay(puzzle, events)
    last = rp.jump(rp.total)
    assert last.solved
    assert last.board == solution
    assert is_goal(last.board)


def test_replay_9x9_dfs_ends_on_solved_board():
    puzzle, solution, events, _ = run(dfs, "easy_1")
    rp = Replay(puzzle, events)
    assert rp.jump(rp.total).board == solution


def test_every_frame_is_a_consistent_board_dfs():
    puzzle, _, events, _ = run(dfs, "medium_1", "first_empty", limit=3000)
    rp = Replay(puzzle, events)
    for _ in range(rp.total):
        assert is_consistent(rp.step_forward().board)


def test_every_frame_is_a_consistent_board_bfs():
    puzzle, _, events, _ = run(bfs, "4x4_2", "first_empty")
    rp = Replay(puzzle, events)
    for _ in range(rp.total):
        assert is_consistent(rp.step_forward().board)


# --- step forward / step back --------------------------------------------
def test_forward_100_then_back_100_gives_the_same_boards():
    puzzle, _, events, _ = run(dfs, "medium_1", "first_empty", limit=3000)
    assert len(events) >= 100
    rp = Replay(puzzle, events)
    start = rp.state
    frames = [rp.state]
    for _ in range(100):
        frames.append(rp.step_forward())
    assert rp.index == 100
    for i in range(100, 0, -1):
        assert rp.state == frames[i]
        rp.step_back()
    assert rp.state == start and rp.at_start


def test_jump_equals_stepping_across_checkpoints():
    puzzle, _, events, _ = run(dfs, "medium_1", "first_empty", limit=3000)
    rp = Replay(puzzle, events)
    seq = [rp.step_forward() for _ in range(min(rp.total, 3 * CHECKPOINT_EVERY + 5))]
    for i in (1, 5, CHECKPOINT_EVERY - 1, CHECKPOINT_EVERY, CHECKPOINT_EVERY + 1,
              2 * CHECKPOINT_EVERY, len(seq)):
        assert rp.jump(i) == seq[i - 1]
    fresh = Replay(puzzle, events)          # a jump straight to the end, no stepping
    assert fresh.jump(len(seq)) == seq[-1]


def test_edges_are_safe():
    puzzle, _, events, _ = run(dfs, "4x4_1")
    rp = Replay(puzzle, events)
    rp.step_back()
    assert rp.index == 0
    rp.jump(10 ** 9)
    assert rp.at_end
    rp.step_forward()
    assert rp.index == rp.total
    rp.jump(-5)
    assert rp.index == 0


def test_empty_event_list():
    puzzle = load_puzzle("4x4_1")
    _, events, _ = dfs.solve(puzzle, "mrv", 100, record_events=False)
    rp = Replay(puzzle, events)
    assert rp.total == 0 and rp.at_start and rp.at_end
    assert rp.state.board == puzzle


def test_puzzle_and_events_are_never_modified():
    puzzle, _, events, _ = run(dfs, "4x4_3")
    puzzle_copy, events_copy = copy.deepcopy(puzzle), copy.deepcopy(events)
    rp = Replay(puzzle, events)
    rp.jump(rp.total)
    rp.jump(0)
    assert puzzle == puzzle_copy and events == events_copy


# --- saved runs ----------------------------------------------------------
def test_saved_dfs_run_replays_to_the_solved_board(tmp_path):
    puzzle, solution, events, _ = run(dfs, "4x4_4")
    path = tmp_path / "dfs_run.json"
    save_run(str(path), puzzle, events)
    board, loaded = load_run(str(path))
    assert board == puzzle
    assert loaded == events                      # cells are tuples again
    rp = Replay(board, loaded)
    assert rp.jump(rp.total).board == solution


# --- what the screen shows -------------------------------------------------
def test_pick_cell_sentence_matches_the_guide():
    assert pick_message((3, 5), [4, 7]) == "Cell (3,5) chosen: only 2 candidates [4, 7]"
    assert pick_message((0, 0), [6]) == "Cell (0,0) chosen: only 1 candidate [6]"
    assert pick_message((1, 1), [1, 2, 3]) == "Cell (1,1) chosen: 3 candidates [1, 2, 3]"


def test_pick_cell_marks_the_chosen_cell():
    puzzle, _, events, _ = run(dfs, "4x4_1")
    rp = Replay(puzzle, events)
    i = next(k for k, e in enumerate(events) if e["type"] == "pick_cell")
    s = rp.jump(i + 1)
    cell = tuple(events[i]["cell"])
    assert rp.cell_status(cell, s) == colors.CHOSEN
    assert s.message.startswith(f"Cell ({cell[0]},{cell[1]}) chosen")


def test_dead_end_then_backtrack_are_red_then_orange():
    puzzle, _, events, _ = run(dfs, "medium_1", "first_empty", limit=3000)
    types = [e["type"] for e in events]
    i = types.index("dead_end")
    rp = Replay(puzzle, events)
    s = rp.jump(i + 1)
    dead = tuple(events[i]["cell"])
    assert s.dead == dead and rp.cell_status(dead, s) == colors.DEAD
    assert s.board[dead[0]][dead[1]] == 0
    assert len(s.culprits) > 0
    assert all(rp.cell_status(c, s) == colors.CULPRIT for c in s.culprits)
    assert "no legal digit" in s.message and "undoing" in s.message
    j = types.index("backtrack", i)
    s2 = rp.jump(j + 1)
    cell = tuple(events[j]["cell"])
    assert rp.cell_status(cell, s2) == colors.BACKTRACK
    assert s2.board[cell[0]][cell[1]] == 0


def test_place_is_green_and_clues_stay_given():
    puzzle, _, events, _ = run(dfs, "4x4_1")
    rp = Replay(puzzle, events)
    i = next(k for k, e in enumerate(events) if e["type"] == "place")
    s = rp.jump(i + 1)
    r, c = events[i]["cell"]
    assert rp.cell_status((r, c), s) == colors.PLACED
    clue = next((r, c) for r in range(4) for c in range(4) if puzzle[r][c])
    assert rp.cell_status(clue, s) == colors.GIVEN


def test_try_is_blue_and_does_not_change_the_board():
    puzzle, _, events, _ = run(dfs, "4x4_1")
    rp = Replay(puzzle, events)
    i = next(k for k, e in enumerate(events) if e["type"] == "try")
    before = rp.jump(i).board
    s = rp.jump(i + 1)
    cell = tuple(events[i]["cell"])
    assert s.board == before
    assert rp.cell_status(cell, s) == colors.TRYING
    assert s.trying == (cell, events[i]["digit"])


def test_stats_and_depth_follow_the_events():
    puzzle, _, events, _ = run(dfs, "4x4_1")
    rp = Replay(puzzle, events)
    for k in (1, len(events) // 2, len(events)):
        s = rp.jump(k)
        assert s.frontier_size == events[k - 1]["frontier_size"]
        assert s.nodes_expanded == events[k - 1]["nodes_expanded"]
    last = rp.jump(rp.total)
    clues = sum(1 for row in puzzle for v in row if v)
    placed = sum(1 for row in last.board for v in row if v) - clues
    assert last.depth == placed


def test_pencil_marks_list_the_legal_digits_of_empty_cells():
    puzzle = load_puzzle("4x4_1")
    rp = Replay(puzzle, [])
    marks = rp.pencil_marks()
    empties = {(r, c) for r in range(4) for c in range(4) if not puzzle[r][c]}
    assert set(marks) == empties
    assert all(isinstance(v, tuple) for v in marks.values())


# --- play / pause / speed --------------------------------------------------
def test_play_pause_speed_and_tick():
    puzzle, _, events, _ = run(dfs, "4x4_1")
    rp = Replay(puzzle, events, speed=10)
    rp.play()
    rp.tick(0.5)                                  # 10 events/s * 0.5 s
    assert rp.index == 5
    rp.pause()
    rp.tick(10)
    assert rp.index == 5
    rp.set_speed(10 ** 9)
    assert rp.speed == Replay.SPEED_MAX
    rp.set_speed(0)
    assert rp.speed == Replay.SPEED_MIN
    rp.set_speed(10 ** 9)
    rp.play()
    rp.tick(1)
    assert rp.at_end and not rp.playing


def test_play_from_the_end_starts_again_and_reset_stops():
    puzzle, _, events, _ = run(dfs, "4x4_1")
    rp = Replay(puzzle, events)
    rp.jump(rp.total)
    rp.play()
    assert rp.index == 0 and rp.playing
    rp.reset()
    assert rp.index == 0 and not rp.playing


# --- informed search uses the same replay (needs src/core/cost.py) ----------
def test_astar_and_greedy_events_replay_to_the_solution():
    registry = pytest.importorskip("src.search.registry")
    for name in ("astar", "greedy"):
        puzzle = load_puzzle("4x4_1")
        solution, events, _ = registry.solve(name, puzzle, "mrv", 5000)
        rp = Replay(puzzle, events)
        assert rp.jump(rp.total).board == solution


# --- colors ----------------------------------------------------------------
def test_color_code():
    assert colors.color_for(colors.TRYING)[0] == colors.BLUE
    assert colors.color_for(colors.PLACED)[0] == colors.GREEN
    assert colors.color_for(colors.DEAD)[0] == colors.RED
    assert colors.color_for(colors.BACKTRACK)[0] == colors.ORANGE
    assert colors.color_for(colors.CHOSEN)[1] == colors.YELLOW
    with pytest.raises(ValueError):
        colors.color_for("purple")
