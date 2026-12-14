# Phase 8: Spot the Intelligence — benchmark observations

## Experimental setup

The benchmark runner in `src/analysis/benchmarks.py` loaded all **20 bundled puzzles**: five 4×4 puzzles and fifteen 9×9 puzzles. Each puzzle was evaluated with BFS, DFS, UCS, Greedy and A*, under both `first_empty` and `mrv`, for **200 attempted runs**. Greedy used `h2`, A* used `h1`, and the uninformed algorithms have no heuristic. Solvers were invoked with event recording off, a **50,000 expanded-node limit**, and a **3.0-second wall-time cap per run**. The first cap is supplied to the solver; the wall cap is enforced by Unix `SIGALRM`.

`results/results.csv` includes the requested columns (`puzzle,difficulty,algorithm,strategy,heuristic,solved,nodes_expanded,max_frontier,path_cost,time`) plus `status`, which distinguishes solved, timeout, node-limit, no-solution and error cases. Failures are retained as rows. A timed-out solver cannot return its internal partial counters through the current solver API; such rows therefore have blank node/frontier/cost fields, `solved=False`, `status=timeout`, and a measured elapsed time close to 3 seconds. There were no node-limit, no-solution or execution-error outcomes in this run.

## What the data says

**MRV was the strongest practical lever in this set.** Across solved runs, mean expansions were **57.7** for MRV versus **1,365.2** for `first_empty` (100 and 97 solved observations, respectively). Mean elapsed time was **0.0204 s** for MRV and **0.1569 s** for `first_empty`. Every MRV run solved; the three timeouts were all `first_empty` runs on hard 9×9 puzzles. The aggregate is descriptive, not a paired statistical test; it includes the same puzzle/algorithm combinations where both completed and excludes timed-out observations from means.

| Algorithm | Solved | Mean expansions, solved runs | Mean time, solved runs |
|---|---:|---:|---:|
| BFS | 40/40 | 1,041.1 | 0.0442 s |
| DFS | 40/40 | 596.6 | 0.0248 s |
| UCS | 40/40 | 1,041.1 | 0.0452 s |
| Greedy | 39/40 | 340.8 | 0.1837 s |
| A* | 38/40 | 467.1 | 0.1456 s |

The table's algorithm means pool both strategies and both board sizes. It does **not** mean that one algorithm uniformly dominates: for example, the expensive Greedy/A* runs reflect heuristic computations and hard `first_empty` cases, while MRV runs are dramatically smaller. BFS and UCS had identical expansions for this particular data and search ordering; this is an observed result, not an assertion that their frontier priorities are generally equivalent. DFS reached a solution with fewer average expansions here, but unlike UCS and A* with an admissible heuristic it does not promise minimum path cost.

The 4×4 set was tractable for all methods and strategies: all 50 runs solved. Mean expansions were 6.24 for `first_empty` and 6.00 for MRV. These five small puzzles are a very small sample and do not demonstrate the 9×9 behavior. On 9×9 hard cases MRV's low-branching cell choice could convert runs that exceed the wall cap with `first_empty` into quick solutions.

The three timed-out combinations were **hard_1 / Greedy / first_empty**, **hard_1 / A* / first_empty**, and **hard_5 / A* / first_empty**. These are kept explicitly in the CSV. Their blank expansion values are not zeros and have not been imputed. The run did not encounter a 50,000-node limit, so the wall timeout—not the node cap—was the limiting mechanism observed here.

## Charts

- `results/charts/nodes_by_algorithm_difficulty.png` — mean expanded nodes by algorithm, board size and supplied difficulty label, among solved runs.
- `results/charts/time_by_algorithm.png` — mean elapsed time by algorithm, among solved runs.
- `results/charts/mrv_vs_first_empty.png` — mean expansions by strategy and algorithm, among solved runs.

The 4×4 data has no difficulty field and is labeled `unspecified`. Charts intentionally average only rows with a completed solution; consult the CSV for the full denominator and limited runs.

## Reproducibility and caveats

From the repository root, run `python -m src.analysis.benchmarks` and then `python -m src.analysis.charts`. The benchmark output is deterministic in puzzle order and algorithm/strategy configuration, but elapsed times vary with hardware/load. The alarm implementation requires Unix interval timers. The node count is the solver's `nodes_expanded` statistic. It is not a count of generated states or all frontier operations. In particular, a timeout leaves only the elapsed wall-clock observation because the existing solver API does not expose live counters. The CSV contains benchmark measurements from the bundled puzzle files, not synthetic results.
