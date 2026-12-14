"""The game window (Phase 7): wires the solver, the replay and the widgets.

Dependency rule: this is the top layer. It imports everything below it, and
nothing imports it. All slow work (a solver run) happens in a worker thread
(``tasks.py``), so the window keeps redrawing and a run can never freeze it.

Two modes:

* **Watch the AI** (default): pick an algorithm and a cell strategy, press
  Solve, and the recorded events are replayed on the board. The latest
  decision is explained in one sentence under the board.
* **Play it yourself**: type digits; broken rules are explained, Hint asks the
  solver for the next safe move.
"""
from __future__ import annotations

import random
import sys
from typing import Any, Dict, Optional, Tuple

import pygame

from src.core.cell_strategy import STRATEGIES
from src.core.state import Board, empty_cells, legal_digits, peers
from src.puzzles.loader import load_puzzle
from src.search import registry
from src.search.heuristics import HEURISTICS
from src.ui import theme
from src.ui.board_view import PLAYER, BoardRender, BoardView
from src.ui.control_panel import ControlPanel
from src.ui.human_mode import ERROR, HINT, INFO, OK, WARNING, WIN, HumanGame
from src.ui.mistake_view import MistakeLog, MistakeView
from src.ui.stats_panel import (RunInfo, draw_compare_card, draw_legend, draw_stats,
                                fmt_int, fmt_time, human_rows, stats_rows)
from src.ui.tasks import TaskRunner
from src.viz import colors
from src.viz.replay import Replay

STRATEGY_LABELS = {"first_empty": "First empty cell", "mrv": "MRV (fewest candidates)"}
HEURISTIC_LABELS = {"h1": "h1 - empty cells", "h2": "h2 - candidate sum"}
NODE_LIMITS = (1_000, 5_000, 20_000, 50_000)
PER_LEVEL = 5                                    # puzzles per difficulty level

EVENT_COLORS = {
    "pick_cell": (214, 170, 0), "try": colors.BLUE, "place": colors.GREEN,
    "dead_end": colors.RED, "backtrack": colors.ORANGE, "goal": colors.GREEN,
}
KIND_COLORS = {OK: colors.GREEN, ERROR: colors.RED, WARNING: colors.ORANGE,
               HINT: colors.BLUE, WIN: colors.GREEN, INFO: theme.MUTED}


# --------------------------------------------------------------------------- #
# work done in the background (plain functions, easy to test)
# --------------------------------------------------------------------------- #

def run_solver(puzzle: Board, algorithm: str, strategy: str, heuristic: Optional[str],
               limit: int, speed: float) -> Dict[str, Any]:
    """One full solver run, turned into everything the window needs."""
    solution, events, stats = registry.solve(algorithm, puzzle, strategy, limit,
                                             heuristic=heuristic)
    replay = Replay(puzzle, events, speed=speed)
    replay.state_at(replay.total)       # builds the checkpoints here, not in the UI thread
    log = MistakeLog(events)
    uses_h = registry.ALGORITHMS[algorithm].uses_heuristic
    run = RunInfo(
        algorithm=registry.ALGORITHMS[algorithm].label, strategy=strategy,
        heuristic=heuristic if uses_h else None, status=stats["status"],
        solve_time=stats["time"], nodes_expanded=stats["nodes_expanded"],
        nodes_generated=stats["nodes_generated"], max_frontier=stats["max_frontier"],
        max_depth=stats["max_depth"], path_cost=stats["path_cost"],
        total_events=len(events), total_dead_ends=log.total,
        empties=len(empty_cells(puzzle)), node_limit=limit)
    return {"replay": replay, "run": run, "log": log, "solution": solution}


def _quiet_solve(algorithm, puzzle, strategy, limit, heuristic):
    """Solve without recording events (fast); older solvers may not accept the flag."""
    try:
        return registry.solve(algorithm, puzzle, strategy, limit,
                              heuristic=heuristic, record_events=False)
    except TypeError:
        return registry.solve(algorithm, puzzle, strategy, limit, heuristic=heuristic)


def run_compare(puzzle: Board, algorithm: str, heuristic: Optional[str],
                limit: int) -> Dict[str, Any]:
    """Same algorithm, every cell strategy: how many nodes does each expand?"""
    rows = []
    for strategy in STRATEGIES:
        _, _, stats = _quiet_solve(algorithm, puzzle, strategy, limit, heuristic)
        rows.append({"strategy": strategy, "status": stats["status"],
                     "nodes": stats["nodes_expanded"], "time": stats["time"]})
    return {"algorithm": registry.ALGORITHMS[algorithm].label, "rows": rows}


def run_reference(puzzle: Board) -> Optional[Board]:
    """The solution the Hint button uses (puzzles have exactly one)."""
    for name in ("dfs", "astar", "bfs"):
        if name in registry.ALGORITHMS:
            solution, _, _ = _quiet_solve(name, puzzle, "mrv", 200_000, None)
            return solution
    return None


def puzzle_id_for(size: int, difficulty: str, k: int) -> str:
    return f"4x4_{k}" if size == 4 else f"{difficulty}_{k}"


# --------------------------------------------------------------------------- #
# the application
# --------------------------------------------------------------------------- #

class App:
    def __init__(self, *, puzzle_id: Optional[str] = None, synchronous: bool = False) -> None:
        pygame.init()
        sys.setswitchinterval(0.002)           # keep the window smooth while a solver runs
        pygame.display.set_caption("Self-Solving Sudoku AI")
        try:
            self.screen = pygame.display.set_mode(theme.WINDOW, pygame.SCALED | pygame.RESIZABLE)
        except pygame.error:
            self.screen = pygame.display.set_mode(theme.WINDOW)
        self.clock = pygame.time.Clock()
        self.fonts = theme.Fonts()
        self.board_view = BoardView()
        self.tasks = TaskRunner(synchronous=synchronous)
        self.mistake_view = MistakeView()
        self.running = True

        # choices
        self.algorithm = "dfs" if "dfs" in registry.ALGORITHMS else next(iter(registry.ALGORITHMS))
        self.strategy = "first_empty"
        self.heuristic = registry.ALGORITHMS[self.algorithm].default_heuristic or "h1"
        self.limit = 20_000
        self.size = 9
        self.difficulty = "medium"
        self.speed = 20.0
        self.pencil_on = False
        self.mode = "ai"                        # "ai" or "human"

        # puzzle and run
        self.puzzle_id = ""
        self.puzzle: Board = ()
        self.n = 9
        self.replay: Optional[Replay] = None
        self.run_info: Optional[RunInfo] = None
        self.mistakes: Optional[MistakeLog] = None
        self.frame_state = None
        self.compare_result: Optional[Dict[str, Any]] = None
        self.solution: Optional[Board] = None
        self.human: Optional[HumanGame] = None
        self.human_time = 0.0
        self.error: Optional[str] = None
        self.clock_time = 0.0

        self.panel = ControlPanel(self._handlers(), **self._panel_options())
        self.load_puzzle(puzzle_id or puzzle_id_for(9, self.difficulty, 1))

    # -- construction helpers ---------------------------------------------
    def _handlers(self):
        return {
            "algorithm": self.on_algorithm, "strategy": self.on_strategy,
            "heuristic": self.on_heuristic, "limit": self.on_limit,
            "size": self.on_size, "difficulty": self.on_difficulty,
            "new_puzzle": self.new_puzzle, "solve": self.solve, "play": self.toggle_play,
            "back": self.step_back, "step": self.step_forward, "end": self.go_end,
            "reset": self.reset, "compare": self.compare, "pencil": self.toggle_pencil,
            "human": self.toggle_human, "hint": self.hint,
            "speed": self.on_speed, "scrub": self.on_scrub,
        }

    def _panel_options(self):
        return dict(
            algorithms=[(k, a.label) for k, a in registry.ALGORITHMS.items()],
            strategies=[(k, STRATEGY_LABELS.get(k, k)) for k in STRATEGIES],
            heuristics=[(k, HEURISTIC_LABELS.get(k, k)) for k in HEURISTICS],
            limits=[(str(n), f"{n:,} nodes") for n in NODE_LIMITS],
            sizes=[("9", "9 x 9"), ("4", "4 x 4")],
            difficulties=[("easy", "Easy"), ("medium", "Medium"), ("hard", "Hard")],
            initial={"algorithm": self.algorithm, "strategy": self.strategy,
                     "heuristic": self.heuristic, "limit": str(self.limit),
                     "size": str(self.size), "difficulty": self.difficulty,
                     "speed": str(self.speed)})

    # -- state helpers ------------------------------------------------------
    @property
    def solving(self) -> bool:
        return self.tasks.busy("solve")

    @property
    def human_mode(self) -> bool:
        return self.mode == "human"

    # -- puzzle -------------------------------------------------------------
    def load_puzzle(self, puzzle_id: str) -> None:
        self.tasks.cancel("solve")
        self.tasks.cancel("compare")
        self.tasks.cancel("reference")
        self.puzzle_id = puzzle_id
        self.puzzle = load_puzzle(puzzle_id)
        self.n = len(self.puzzle)
        self.replay = self.run_info = self.mistakes = self.frame_state = None
        self.compare_result = None
        self.solution = None
        self.error = None
        self.human = HumanGame(self.puzzle)
        self.human_time = 0.0
        self.mistake_view.reset()
        self.tasks.submit("reference", run_reference, self.puzzle)

    def new_puzzle(self) -> None:
        """A different puzzle of the current size and difficulty."""
        current = self.puzzle_id
        choices = [puzzle_id_for(self.size, self.difficulty, k) for k in range(1, PER_LEVEL + 1)]
        choices = [c for c in choices if c != current] or choices
        self.load_puzzle(random.choice(choices))

    # -- handlers: choices ---------------------------------------------------
    def on_algorithm(self, key: str) -> None:
        self.algorithm = key
        default = registry.ALGORITHMS[key].default_heuristic
        if default:
            self.heuristic = default
            self.panel.dropdowns["heuristic"].value = default

    def on_strategy(self, key: str) -> None:
        self.strategy = key

    def on_heuristic(self, key: str) -> None:
        self.heuristic = key

    def on_limit(self, key: str) -> None:
        self.limit = int(key)

    def on_size(self, key: str) -> None:
        self.size = int(key)
        self.load_puzzle(puzzle_id_for(self.size, self.difficulty, 1))

    def on_difficulty(self, key: str) -> None:
        self.difficulty = key
        self.load_puzzle(puzzle_id_for(self.size, self.difficulty, 1))

    def on_speed(self, value: float) -> None:
        self.speed = float(value)
        if self.replay:
            self.replay.set_speed(self.speed)

    def on_scrub(self, value: float) -> None:
        if self.replay:
            self.replay.pause()
            self.replay.jump(int(value))
            self.mistake_view.reset()

    # -- handlers: running ------------------------------------------------------
    def solve(self) -> None:
        if self.human_mode or self.solving:
            return
        self.error = None
        self.replay = self.run_info = self.mistakes = self.frame_state = None
        self.mistake_view.reset()
        uses_h = registry.ALGORITHMS[self.algorithm].uses_heuristic
        self.tasks.submit("solve", run_solver, self.puzzle, self.algorithm, self.strategy,
                          self.heuristic if uses_h else None, self.limit, self.speed)

    def compare(self) -> None:
        if self.human_mode or self.tasks.busy("compare"):
            return
        uses_h = registry.ALGORITHMS[self.algorithm].uses_heuristic
        self.compare_result = None
        self.tasks.submit("compare", run_compare, self.puzzle, self.algorithm,
                          self.heuristic if uses_h else None, self.limit)

    def toggle_play(self) -> None:
        if self.replay:
            self.replay.toggle()

    def step_forward(self) -> None:
        if self.replay:
            self.replay.pause()
            self.replay.step_forward()
            self.mistake_view.reset()

    def step_back(self) -> None:
        if self.replay:
            self.replay.pause()
            self.replay.step_back()
            self.mistake_view.reset()

    def go_end(self) -> None:
        if self.replay:
            self.replay.pause()
            self.replay.jump(self.replay.total)

    def reset(self) -> None:
        if self.human_mode:
            self.human.reset()
            self.human_time = 0.0
        elif self.replay:
            self.replay.reset()
            self.mistake_view.reset()

    def toggle_pencil(self) -> None:
        self.pencil_on = not self.pencil_on

    def toggle_human(self) -> None:
        self.mode = "ai" if self.human_mode else "human"
        if self.human_mode and self.replay:
            self.replay.pause()

    def hint(self) -> None:
        if self.human_mode:
            self.human.hint()

    # -- background results ---------------------------------------------------------
    def poll_tasks(self) -> None:
        for result in self.tasks.poll():
            if result.error is not None:
                if result.name != "reference":
                    self.error = f"Solver error: {result.error}"
                continue
            if result.name == "solve":
                v = result.value
                self.replay, self.run_info, self.mistakes = v["replay"], v["run"], v["log"]
                self.replay.play()
            elif result.name == "compare":
                self.compare_result = result.value
            elif result.name == "reference":
                self.solution = result.value
                self.human.set_solution(result.value)

    # -- events ------------------------------------------------------------------
    def handle_event(self, event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            self.on_key(event)
        elif event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
            if self.panel.handle_event(event):
                return
            if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.human_mode):
                self.human.select(self.board_view.cell_at(event.pos, self.n))

    def on_key(self, event) -> None:
        if event.key == pygame.K_ESCAPE:
            self.panel.close_dropdowns()
            return
        if self.human_mode:
            ch = event.unicode
            if ch and ch in "123456789":
                self.human.place(int(ch))
            elif event.key in (pygame.K_BACKSPACE, pygame.K_DELETE) or ch == "0":
                self.human.clear()
            elif event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
                dr = {pygame.K_UP: -1, pygame.K_DOWN: 1}.get(event.key, 0)
                dc = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}.get(event.key, 0)
                self.human.move_selection(dr, dc)
            elif event.key == pygame.K_h:
                self.hint()
            return
        keys = {pygame.K_SPACE: self.toggle_play, pygame.K_RIGHT: self.step_forward,
                pygame.K_LEFT: self.step_back, pygame.K_HOME: self.reset,
                pygame.K_END: self.go_end, pygame.K_s: self.solve}
        action = keys.get(event.key)
        if action:
            action()

    # -- per-frame update -------------------------------------------------------------
    def update(self, dt: float) -> None:
        self.clock_time += dt
        self.poll_tasks()
        if self.human_mode:
            if not self.human.is_solved:
                self.human_time += dt
        elif self.replay:
            self.mistake_view.tick(self.replay, dt)
        self.frame_state = self.replay.state if self.replay else None
        self.sync_controls()

    def sync_controls(self) -> None:
        p, b, human = self.panel, self.panel.buttons, self.human_mode
        busy = self.solving
        has = self.replay is not None
        for name in ("algorithm", "strategy", "limit"):
            p.dropdowns[name].enabled = not human
        p.dropdowns["heuristic"].enabled = (
            not human and registry.ALGORITHMS[self.algorithm].uses_heuristic)
        p.dropdowns["difficulty"].enabled = self.size == 9
        b["solve"].enabled = not human and not busy
        b["play"].enabled = has and not human
        b["play"].label = "Pause" if has and self.replay.playing else "Play"
        for name in ("back", "step", "end"):
            b[name].enabled = has and not human
        b["reset"].enabled = (has or human) and not busy
        b["compare"].enabled = not human and not self.tasks.busy("compare")
        b["hint"].enabled = human
        b["human"].active = human
        b["pencil"].active = self.pencil_on
        p.scrub.enabled = has and not human
        if has:
            p.scrub.set_range(0, max(1, self.replay.total))
            p.scrub.set_value(self.replay.index)

    # -- what to show ---------------------------------------------------------------------
    def render_ai(self) -> BoardRender:
        n, givens = self.n, {(r, c) for r in range(self.n) for c in range(self.n) if self.puzzle[r][c]}
        pulse = self.mistake_view.flash(self.clock_time)
        if self.replay is None:
            statuses = {cell: colors.GIVEN for cell in givens}
            pencil = ({cell: legal_digits(self.puzzle, *cell) for cell in empty_cells(self.puzzle)}
                      if self.pencil_on else None)
            return BoardRender(n, self.puzzle, statuses, pencil=pencil, pulse=pulse)
        rep, state = self.replay, self.frame_state
        statuses = {(r, c): rep.cell_status((r, c), state) for r in range(n) for c in range(n)}
        transient: Dict[Tuple[int, int], int] = {}
        if state.trying:
            transient[state.trying[0]] = state.trying[1]
        if state.backtracking and state.index:
            transient[state.backtracking] = rep.events[state.index - 1].get("digit", 0)
        pencil = rep.pencil_marks(state) if self.pencil_on else None
        return BoardRender(n, state.board, statuses, transient, pencil, focus=state.chosen,
                           pulse=pulse)

    def render_human(self) -> BoardRender:
        g, n = self.human, self.n
        statuses: Dict[Tuple[int, int], str] = {}
        for r in range(n):
            for c in range(n):
                if (r, c) in g.givens:
                    statuses[(r, c)] = colors.GIVEN
                elif g.board[r][c]:
                    statuses[(r, c)] = PLAYER
        tint: Dict[Tuple[int, int], tuple] = {}
        if g.selected:
            for cell in peers(*g.selected, n):
                tint[cell] = theme.PEER_TINT
            tint[g.selected] = theme.SELECT_TINT
        last = g.last
        if last:
            for cell in last.region:
                tint[cell] = theme.ERROR_TINT
            for cell in last.cells:
                statuses[cell] = colors.CULPRIT
            if last.dead:
                statuses[last.dead] = colors.DEAD
            if last.hint_cell:
                statuses[last.hint_cell] = colors.PLACED
        for cell in g.flagged:
            statuses[cell] = colors.CULPRIT
        pencil = g.pencil_marks() if self.pencil_on else None
        return BoardRender(n, g.board, statuses, pencil=pencil, selected=g.selected, tint=tint,
                           pulse=self.mistake_view.flash(self.clock_time))

    def header(self) -> Tuple[str, Optional[tuple]]:
        """(text, banner color or None). A color means 'draw it as a banner'."""
        if self.human_mode:
            last = self.human.last
            if last and last.dead:
                return f"Mistake: cell ({last.dead[0]},{last.dead[1]}) has no legal digit", colors.RED
            if self.human.is_solved:
                return "Solved!", colors.GREEN
            return "Your turn", None
        if self.replay and not self.solving:
            banner = self.mistake_view.banner(self.replay)
            if banner:
                return banner.text, banner.color
            if self.replay.at_end and self.run_info:
                if self.run_info.status == "limit_reached":
                    return "Stopped: limit reached", theme.STOP
                if self.run_info.status == "solved":
                    return "Solved!", colors.GREEN
                return "No solution", theme.STOP
        return "Self-Solving Sudoku AI", None

    def message(self) -> Tuple[str, tuple]:
        """The one-sentence explanation of the latest decision, with its chip color."""
        if self.error:
            return self.error, colors.RED
        if self.human_mode:
            last = self.human.last
            if last:
                return last.message, KIND_COLORS.get(last.kind, theme.MUTED)
            return (f"Click a cell and type a digit (1-{self.n}). Backspace clears it. "
                    f"Hint asks the solver for the next safe move."), theme.MUTED
        if self.solving:
            return f"Running {registry.ALGORITHMS[self.algorithm].label}...", colors.BLUE
        if self.replay is None:
            return ("Choose an algorithm and a cell strategy, then press Solve. "
                    "Space = play/pause, arrows = step."), theme.MUTED
        rep, run, state = self.replay, self.run_info, self.frame_state
        if rep.at_end and rep.total:
            if run.status == "solved":
                return (f"Solved! {fmt_int(run.nodes_expanded)} nodes expanded, "
                        f"{run.total_dead_ends} dead ends, solver time {fmt_time(run.solve_time)}."), colors.GREEN
            if run.status == "limit_reached":
                return (f"Stopped: limit reached after {fmt_int(run.nodes_expanded)} expanded nodes. "
                        f"Try MRV, another algorithm or a higher node limit."), theme.STOP
            return "No solution exists for this puzzle.", theme.STOP
        if rep.index == 0:
            return (f"{fmt_int(rep.total)} events recorded. Press Play (Space) to watch "
                    f"the AI think."), colors.BLUE
        kind = rep.events[rep.index - 1]["type"]
        return state.message, EVENT_COLORS.get(kind, theme.MUTED)

    # -- drawing -----------------------------------------------------------------------------
    def draw(self) -> None:
        s, f = self.screen, self.fonts
        mouse = pygame.mouse.get_pos()
        s.fill(theme.BG)
        self._draw_header()
        render = self.render_human() if self.human_mode else self.render_ai()
        self.board_view.draw(s, f, render)
        if self.solving:
            self._draw_busy()

        self.panel.draw(s, f, mouse)
        speed = self.speed if not self.replay else self.replay.speed
        scrub = f"{self.replay.index} / {self.replay.total}" if self.replay else "-"
        self.panel.draw_values(s, f, f"{speed:g} ev/s", scrub)
        info = f"{self.puzzle_id}  -  {len(empty_cells(self.puzzle))} empty cells"
        s.blit(f.tiny().render(info, True, theme.MUTED), (theme.PANEL_X, 228))
        draw_compare_card(s, f, ControlPanel.COMPARE_BOX, self.compare_result,
                          busy=self.tasks.busy("compare"))

        self._draw_message()
        if self.human_mode:
            rows = human_rows(self.human, self.human_time)
        else:
            state = self.frame_state
            dead = self.mistakes.count_through(self.replay.index) if self.mistakes else 0
            rows = stats_rows(self.run_info, state, dead, self.solving,
                              at_end=bool(self.replay and self.replay.at_end))
        draw_stats(s, f, theme.STATS_BOX, rows)
        draw_legend(s, f, theme.LEGEND_BOX)
        self.panel.draw_popups(s, f, mouse)

    def _draw_header(self) -> None:
        text, color = self.header()
        box = theme.HEADER_BOX
        if color:
            pygame.draw.rect(self.screen, color, box, border_radius=8)
            img = self.fonts.bold().render(theme.fit_text(self.fonts.bold(), text, box.w - 20),
                                           True, (255, 255, 255))
            self.screen.blit(img, (box.x + 12, box.y + (box.h - img.get_height()) // 2))
        else:
            img = self.fonts.title().render(text, True, theme.INK)
            self.screen.blit(img, (box.x, box.y + (box.h - img.get_height()) // 2))

    def _draw_message(self) -> None:
        text, chip = self.message()
        box = theme.MESSAGE_BOX
        pygame.draw.rect(self.screen, theme.CARD, box, border_radius=10)
        pygame.draw.rect(self.screen, theme.LINE, box, width=1, border_radius=10)
        pygame.draw.rect(self.screen, chip, (box.x + 12, box.y + 11, 18, 18), border_radius=5)
        font = self.fonts.get(26)
        img = font.render(theme.fit_text(font, text, box.w - 64), True, theme.INK)
        self.screen.blit(img, (box.x + 42, box.y + (box.h - img.get_height()) // 2))

    def _draw_busy(self) -> None:
        box = self.board_view.board_box(self.n)
        veil = pygame.Surface((box.w, box.h), pygame.SRCALPHA)
        veil.fill((255, 255, 255, 200))
        self.screen.blit(veil, (box.x, box.y))
        dots = "." * (1 + int(self.clock_time * 3) % 3)
        label = registry.ALGORITHMS[self.algorithm].label
        img = self.fonts.title().render(f"{label} is thinking{dots}", True, theme.INK)
        self.screen.blit(img, img.get_rect(center=box.center))

    # -- main loop --------------------------------------------------------------------------------
    def run(self) -> None:
        while self.running:
            dt = min(0.1, self.clock.tick(60) / 1000.0)
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()
            pygame.display.flip()
        pygame.quit()

    def save_screenshot(self, path: str) -> None:
        """Draw one frame and write it to ``path`` (used by tools/make_screenshots.py)."""
        self.update(0.0)
        self.draw()
        pygame.image.save(self.screen, path)


def main(argv=None) -> None:
    import argparse
    parser = argparse.ArgumentParser(description="Self-Solving Sudoku AI")
    parser.add_argument("--puzzle", help="puzzle id to start with, e.g. medium_2 or 4x4_1")
    args = parser.parse_args(argv)
    App(puzzle_id=args.puzzle).run()
