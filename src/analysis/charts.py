"""Generate Phase 8 benchmark charts from results/results.csv.

Usage: ``python -m src.analysis.charts``. Only solved numeric observations are
included in time/node aggregates; limited/failed runs remain visible in the CSV.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "results" / "results.csv"
CHART_DIR = ROOT / "results" / "charts"
ALGORITHMS = ["bfs", "dfs", "ucs", "greedy", "astar"]


def _load():
    with CSV_PATH.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def create_charts():
    rows = _load()
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    solved = [r for r in rows if r.get("solved") == "True"]

    # Expanded nodes, split by board size and puzzle difficulty.
    groups = defaultdict(list)
    for row in solved:
        try:
            size = "4x4" if row["puzzle"].startswith("4x4_") else "9x9"
            groups[(size, row["difficulty"], row["algorithm"])].append(float(row["nodes_expanded"]))
        except (ValueError, KeyError):
            continue
    categories = sorted({(size, diff) for size, diff, _ in groups})
    fig, ax = plt.subplots(figsize=(max(9, len(categories) * 1.05), 5.4))
    width = 0.15
    x = list(range(len(categories)))
    for idx, alg in enumerate(ALGORITHMS):
        vals = [sum(groups[(s, d, alg)]) / len(groups[(s, d, alg)]) if groups[(s, d, alg)] else float("nan")
                for s, d in categories]
        ax.bar([v + (idx - 2) * width for v in x], vals, width, label=alg.upper() if alg != "greedy" else "Greedy")
    ax.set_xticks(x, [f"{s}\n{d}" for s, d in categories])
    ax.set_ylabel("Mean nodes expanded (solved runs)")
    ax.set_title("Search effort by algorithm, board size and difficulty")
    ax.legend(ncol=5, fontsize=8)
    ax.grid(axis="y", alpha=.25)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "nodes_by_algorithm_difficulty.png", dpi=160)
    plt.close(fig)

    times = defaultdict(list)
    for r in solved:
        try:
            times[r["algorithm"]].append(float(r["time"]))
        except (ValueError, KeyError):
            pass
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar([a.upper() if a != "greedy" else "Greedy" for a in ALGORITHMS],
           [sum(times[a]) / len(times[a]) if times[a] else 0 for a in ALGORITHMS],
           color=["#4c78a8", "#f58518", "#54a24b", "#e45756", "#72b7b2"])
    ax.set_ylabel("Mean elapsed seconds (solved runs)")
    ax.set_title("Mean solve time by algorithm")
    ax.grid(axis="y", alpha=.25)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "time_by_algorithm.png", dpi=160)
    plt.close(fig)

    strategy_groups = defaultdict(list)
    for r in solved:
        try:
            strategy_groups[(r["strategy"], r["algorithm"])].append(float(r["nodes_expanded"]))
        except (ValueError, KeyError):
            pass
    fig, ax = plt.subplots(figsize=(9, 5))
    width = .35
    x = list(range(len(ALGORITHMS)))
    for offset, strategy in [(-width / 2, "first_empty"), (width / 2, "mrv")]:
        vals = [sum(strategy_groups[(strategy, alg)]) / len(strategy_groups[(strategy, alg)])
                if strategy_groups[(strategy, alg)] else 0 for alg in ALGORITHMS]
        ax.bar([v + offset for v in x], vals, width, label=strategy)
    ax.set_xticks(x, [a.upper() if a != "greedy" else "Greedy" for a in ALGORITHMS])
    ax.set_ylabel("Mean nodes expanded (solved runs)")
    ax.set_title("MRV vs first_empty: search effort")
    ax.legend()
    ax.grid(axis="y", alpha=.25)
    fig.tight_layout()
    fig.savefig(CHART_DIR / "mrv_vs_first_empty.png", dpi=160)
    plt.close(fig)
    return sorted(str(p) for p in CHART_DIR.glob("*.png"))


if __name__ == "__main__":
    for path in create_charts():
        print(path)
