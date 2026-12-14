# Phase 8: Agent View — where the search intelligence lives

In this Sudoku agent, a state is an immutable board and an action fills one selected empty cell with one legal digit. The solver's behavior is shaped by two separate decisions: the **cell strategy** picks the next variable, and the **search algorithm** picks the next board from its frontier. These mechanisms are directly implemented in `src/core/cell_strategy.py` and `src/search/` and were exercised across all bundled puzzles in the Phase 8 CSV.

## Variable choice: first empty versus MRV

`first_empty` takes the first empty cell in row-major order. It is simple and repeatable, but can choose a cell with many candidates while a more constrained cell elsewhere could quickly expose a contradiction. MRV (`mrv`) selects the empty cell with the fewest legal digits; zero candidates form a dead end and one candidate forces the move. This is a form of constraint-aware variable ordering, not a different search algorithm.

The actual experiment shows how strongly that choice mattered on this corpus. Of 100 MRV runs, all solved, with a mean of **57.7 expansions** and **0.0204 seconds**. For `first_empty`, 97 of 100 completed and solved; solved runs averaged **1,365.2 expansions** and **0.1569 seconds**. There were three 3-second timeouts, all with `first_empty` on difficult 9×9 puzzle/algorithm combinations. On the 4×4 subset, strategy differences were small: 6.00 versus 6.24 mean expansions. So the benefit is especially apparent in the larger, more branching cases represented here.

## Frontier policy: five algorithms

All algorithms use the shared expansion machinery in `src/search/search_core.py`, but choose the next frontier item differently:

- **BFS** uses a FIFO queue, so earlier generated states are expanded first.
- **DFS** uses a LIFO stack, following a branch deeply before backtracking.
- **UCS** prioritizes accumulated path cost `g`. The project cost for a placement is the number of legal digits in its selected cell at that moment.
- **Greedy** prioritizes heuristic `h` alone. The benchmark runner explicitly selects `h2`, the sum of candidate counts.
- **A*** prioritizes `g + h`; the runner explicitly selects `h1`, the number of empty cells. The project's heuristic documentation identifies `h1` as admissible and consistent for this cost model.

Measured solver totals were: BFS 40/40 solved (mean 1,041.1 expansions), DFS 40/40 (596.6), UCS 40/40 (1,041.1), Greedy 39/40 (340.8 among solved runs), and A* 38/40 (467.1 among solved runs). The means combine board sizes and strategies, and wall-clock time includes heuristic evaluation, so they should not be treated as an algorithm-only complexity comparison. Nor does lower expansion count by itself prove better solution quality: DFS/Greedy can return a non-minimal-cost solution; UCS and A* with `h1` have the relevant optimality guarantees under the documented conditions.

## Limits and a truthful failure signal

The benchmark used a **50,000-node cap** and a **3-second wall cap per run**. The shared solver can report `limit_reached` when the node cap is met; the timer protects against high per-node work or expensive runs before that threshold. The measured batch had zero node-cap exits and exactly three wall timeouts: hard_1/Greedy/first_empty, hard_1/A*/first_empty, and hard_5/A*/first_empty. These appear in `results/results.csv` with `solved=False` and `status=timeout`; counter columns are blank because the current API returns no partial statistics when interrupted. The analysis does not convert a timeout into a claim of unsolvability.

## Reading the results carefully

The 200 rows form a complete design over 20 supplied puzzles × five algorithms × two strategies. The data consists only of runs against local puzzle files; no synthetic benchmark rows were created. Comparisons are descriptive: there is no random sampling, repeated timing trial, or confidence interval. Runtime measurements are machine-dependent, while node counts are a more stable measure of work for this implementation. The complete results, including the three non-completions, are in `results/results.csv`; the companion `08_spot_the_intelligence.md` gives setup, aggregate tables and chart descriptions.
