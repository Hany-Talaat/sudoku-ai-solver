"""Run reproducible, bounded Phase 8 search benchmarks over bundled puzzles.

From the repository root: ``python -m src.analysis.benchmarks``.
Each puzzle/algorithm/strategy combination is recorded, including resource-limited
runs. The timeout uses SIGALRM (Unix); node limit remains the portable primary cap.
"""
from __future__ import annotations

import csv
import json
import signal
import time
from pathlib import Path
from typing import Any

from src.search.registry import ALGORITHMS, solve

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "src" / "puzzles" / "data"
RESULT_PATH = ROOT / "results" / "results.csv"
NODE_LIMIT = 50_000
TIME_LIMIT_SECONDS = 3.0
FIELDS = ["puzzle", "difficulty", "algorithm", "strategy", "heuristic", "solved",
          "nodes_expanded", "max_frontier", "path_cost", "time"]
ALGORITHM_ORDER = ["bfs", "dfs", "ucs", "greedy", "astar"]
STRATEGIES = ["first_empty", "mrv"]


class _RunTimeout(Exception):
    pass


def _alarm_handler(_signum, _frame):
    raise _RunTimeout


def load_puzzles() -> list[dict[str, Any]]:
    puzzles = []
    for filename in ("puzzles_4x4.json", "puzzles_9x9.json"):
        for raw in json.loads((DATA_DIR / filename).read_text(encoding="utf-8")):
            item = dict(raw)
            item["difficulty"] = item.get("difficulty", "unspecified")
            item["board"] = tuple(tuple(row) for row in item["board"])
            puzzles.append(item)
    return puzzles


def _run_one(puzzle: dict[str, Any], algorithm: str, strategy: str) -> dict[str, Any]:
    heuristic = {"greedy": "h2", "astar": "h1"}.get(algorithm, "")
    started = time.perf_counter()
    stats: dict[str, Any] = {}
    status = "timeout"
    old_handler = signal.signal(signal.SIGALRM, _alarm_handler)
    signal.setitimer(signal.ITIMER_REAL, TIME_LIMIT_SECONDS)
    try:
        _, _, stats = solve(algorithm, puzzle["board"], strategy, NODE_LIMIT,
                            heuristic=heuristic or None, record_events=False)
        status = str(stats.get("status", "unknown"))
    except _RunTimeout:
        status = "timeout"
    except Exception as exc:  # Failures are data, not omissions.
        status = "error:" + type(exc).__name__
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)
    elapsed = time.perf_counter() - started
    return {
        "puzzle": puzzle["id"], "difficulty": puzzle["difficulty"],
        "algorithm": algorithm, "strategy": strategy, "heuristic": heuristic,
        "solved": status == "solved",
        "nodes_expanded": stats.get("nodes_expanded", ""),
        "max_frontier": stats.get("max_frontier", ""),
        "path_cost": stats.get("path_cost", ""),
        "time": round(elapsed, 6),
        "status": status,
    }


def run_benchmarks(output: Path = RESULT_PATH) -> list[dict[str, Any]]:
    if not hasattr(signal, "setitimer"):
        raise RuntimeError("This runner requires Unix interval timers for wall-time caps")
    puzzles = load_puzzles()
    rows = []
    output.parent.mkdir(parents=True, exist_ok=True)
    for puzzle in puzzles:
        for algorithm in ALGORITHM_ORDER:
            if algorithm not in ALGORITHMS:
                for strategy in STRATEGIES:
                    rows.append({"puzzle": puzzle["id"], "difficulty": puzzle["difficulty"],
                                 "algorithm": algorithm, "strategy": strategy,
                                 "heuristic": {"greedy": "h2", "astar": "h1"}.get(algorithm, ""),
                                 "solved": False, "nodes_expanded": "", "max_frontier": "",
                                 "path_cost": "", "time": "", "status": "missing_implementation"})
                continue
            for strategy in STRATEGIES:
                row = _run_one(puzzle, algorithm, strategy)
                rows.append(row)
                print(f"{puzzle['id']} {algorithm}/{strategy}: {row['status']} "
                      f"expanded={row['nodes_expanded']} time={row['time']:.3f}s", flush=True)
    # Status supplements the requested schema to distinguish no-solution, node cap,
    # timeout and execution failure. The core requested fields stay unchanged.
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS + ["status"])
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    run_benchmarks()
