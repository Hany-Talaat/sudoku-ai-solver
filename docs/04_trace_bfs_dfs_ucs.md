# Phase 4: Hand trace of BFS, DFS and UCS

> Deliverable for Phase 4 (lab 4). The trace is worked out by hand from the
> rules of each algorithm, then checked against the code. The notebook
> `notebooks/lab_search_trace.ipynb` and `tests/test_ucs.py`
> (`test_trace_pop_order_matches_hand_trace`) repeat the check automatically.

## 1. The puzzle and supported board sizes

The project solver supports both **4x4 and 9x9** boards using the same
implementation. This document uses a 4x4 puzzle only for the detailed hand
trace, because its complete frontier can be displayed and checked step by
step. The 9x9 puzzles are exercised separately by the automated tests and the
UCS results below.

## 1a. Trace puzzle

A 4x4 puzzle with 6 empty cells. The cell strategy is **first empty** (row-major),
so the first cell filled is (0,0).

```
. . | 1 4
1 4 | 2 3
---------
4 . | 3 .
. . | 4 1
```

Cost model (`src/core/cost.py`): a placement in a cell with k legal digits costs k.

Note on the map: the lab sheet's graph was not in the uploaded files, so this
Sudoku tree is used as the trace map. The procedure (pop, goal test, expand,
push) is the same for any graph.

## 2. The search tree

Each node is named with a letter. The label on an edge is the placed digit and the
cost of that placement, `digit (k)`. The cell in each node is the one chosen by the
first-empty strategy.

```
R  (g=0)  cell (0,0): candidates 2, 3
├─ 2 (k=2) → A  (g=2)  cell (0,1): candidates 3
│   └─ 3 (k=1) → A1 (g=3)  cell (2,1): candidates 1, 2
│       ├─ 1 (k=2) → A11 (g=5)  cell (2,3): candidates 2
│       │   └─ 2 (k=1) → A111 (g=6)  cell (3,0): candidates 3
│       │       └─ 3 (k=1) → A1111 (g=7)  cell (3,1): candidates 2
│       │           └─ 2 (k=1) → A*  (g=8)  GOAL
│       └─ 2 (k=2) → A12 (g=5)  cell (2,3): no legal digit  DEAD END
└─ 3 (k=2) → B  (g=2)  cell (0,1): candidates 2
    └─ 2 (k=1) → B1 (g=3)  cell (2,1): candidates 1
        └─ 1 (k=1) → B11 (g=4)  cell (2,3): candidates 2
            └─ 2 (k=1) → B111 (g=5)  cell (3,0): candidates 2
                └─ 2 (k=1) → B1111 (g=6)  cell (3,1): candidates 3
                    └─ 3 (k=1) → B*  (g=7)  GOAL
```

Two solutions: `A*` with cost 8 and `B*` with cost 7. There are 12 non-goal
nodes and one dead end (`A12`).

## 3. BFS (FIFO queue)

Expansion order: R, A, B, A1, B1, A11, A12, B11, A111, B111, A1111, B1111
(12 expanded). The goal node is popped as `A*`.

| Step | Popped (g) | Frontier after the step (front first) | Visited (expanded so far) |
|---|---|---|---|
| 1 | R (0) | A, B | {R} |
| 2 | A (2) | B, A1 | {R, A} |
| 3 | B (2) | A1, B1 | {R, A, B} |
| 4 | A1 (3) | B1, A11, A12 | {R, A, B, A1} |
| 5 | B1 (3) | A11, A12, B11 | {R, A, B, A1, B1} |
| 6 | A11 (5) | A12, B11, A111 | {R, A, B, A1, B1, A11} |
| 7 | A12 (5), dead end | B11, A111 | {R, A, B, A1, B1, A11, A12} |
| 8 | B11 (4) | A111, B111 | {R, A, B, A1, B1, A11, A12, B11} |
| 9 | A111 (6) | B111, A1111 | {R, A, B, A1, B1, A11, A12, B11, A111} |
| 10 | B111 (5) | A1111, B1111 | {R, A, B, A1, B1, A11, A12, B11, A111, B111} |
| 11 | A1111 (7) | B1111, A* | {R, A, B, A1, B1, A11, A12, B11, A111, B111, A1111} |
| 12 | B1111 (6) | A*, B* | {R, A, B, A1, B1, A11, A12, B11, A111, B111, A1111, B1111} |
| 13 | A* (8) goal | stop (B* still queued) | {R, A, B, A1, B1, A11, A12, B11, A111, B111, A1111, B1111} |

Result: solution `A*`, **cost 8**, 12 expanded.

## 4. DFS (LIFO stack, smallest digit on top)

Expansion order: R, A, A1, A11, A111, A1111 (6 expanded). Top of stack first.

| Step | Popped (g) | Frontier after the step (front first) | Visited (expanded so far) |
|---|---|---|---|
| 1 | R (0) | A, B | {R} |
| 2 | A (2) | A1, B | {R, A} |
| 3 | A1 (3) | A11, A12, B | {R, A, A1} |
| 4 | A11 (5) | A111, A12, B | {R, A, A1, A11} |
| 5 | A111 (6) | A1111, A12, B | {R, A, A1, A11, A111} |
| 6 | A1111 (7) | A*, A12, B | {R, A, A1, A11, A111, A1111} |
| 7 | A* (8) goal | stop | {R, A, A1, A11, A111, A1111} |

Result: solution `A*`, **cost 8**, 6 expanded. DFS never looks at `B`, which holds
the cheaper solution.

## 5. UCS (min-heap ordered by (g, counter))

Expansion order: R, A, B, A1, B1, B11, A11, A12, B111, A111, B1111, A1111
(12 expanded). The frontier shows `g` in brackets; the front is the next node out.

| Step | Popped (g) | Frontier after the step (front first) | Visited (expanded so far) |
|---|---|---|---|
| 1 | R (0) | A(2), B(2) | {R} |
| 2 | A (2) | B(2), A1(3) | {R, A} |
| 3 | B (2) | A1(3), B1(3) | {R, A, B} |
| 4 | A1 (3) | B1(3), A11(5), A12(5) | {R, A, B, A1} |
| 5 | B1 (3) | B11(4), A11(5), A12(5) | {R, A, B, A1, B1} |
| 6 | B11 (4) | A11(5), A12(5), B111(5) | {R, A, B, A1, B1, B11} |
| 7 | A11 (5) | A12(5), B111(5), A111(6) | {R, A, B, A1, B1, B11, A11} |
| 8 | A12 (5), dead end | B111(5), A111(6) | {R, A, B, A1, B1, B11, A11, A12} |
| 9 | B111 (5) | A111(6), B1111(6) | {R, A, B, A1, B1, B11, A11, A12, B111} |
| 10 | A111 (6) | B1111(6), A1111(7) | {R, A, B, A1, B1, B11, A11, A12, B111, A111} |
| 11 | B1111 (6) | A1111(7), B*(7) | {R, A, B, A1, B1, B11, A11, A12, B111, A111, B1111} |
| 12 | A1111 (7) | B*(7), A*(8) | {R, A, B, A1, B1, B11, A11, A12, B111, A111, B1111, A1111} |
| 13 | B* (7) goal | stop (A*(8) still queued) | {R, A, B, A1, B1, B11, A11, A12, B111, A111, B1111, A1111} |

Result: solution `B*`, **cost 7**, 12 expanded. It is the cheapest solution.

Why UCS finds `B*` and not `A*`: after step 5, `B11` has g=4 and is cheaper than
every node waiting in the frontier, so the cheap branch is finished first. `A*` has
g=8 and waits in the heap until everything with a smaller g has left.

Tie-break in step 12: `A1111` and `B*` both have g=7. `A1111` was pushed
earlier (smaller counter), so it leaves first and `B*` follows.

## 6. Side-by-side verdict on this puzzle

| Algorithm | Expanded | Solution found | Cost (k model) | Cheapest? |
|---|---|---|---|---|
| BFS | 12 | `A*` | 8 | No |
| DFS | 6 | `A*` | 8 | No |
| UCS | 12 | `B*` | 7 | Yes |

BFS and DFS return the first solution they meet, which here is the costlier one.
Their `stats["path_cost"]` is the Phase 3 unit cost (6 for both), so use the
k-model cost when comparing with UCS.

## 7. Verdict table (confirmed by this trace)

| Algorithm | Complete? | Optimal? | Reason |
|---|---|---|---|
| BFS | Yes | No (with the k model) | Finds the shallowest solution first. All solutions have the same depth, so it ignores the costs. |
| DFS | Yes (finite tree) | No | Returns the first solution in the leftmost branch, here `A*`. |
| UCS | Yes | Yes | Goal test at pop time, costs >= 1, finite tree. Pops in non-decreasing g. |

## 8. Results of UCS on the 9x9 puzzles (MRV, from `ucs.solve`)

| Puzzle | Empty cells | Expanded | Path cost |
|---|---|---|---|
| easy_1 … easy_5 | 35 each | 35 each | 35 each |
| medium_1 | 45 | 45 | 45 |
| medium_2 | 45 | 60 | 46 |
| medium_3 … medium_5 | 45 | 45 each | 45 each |
| hard_1 | 53 | 375 | 57 |
| hard_2 | 53 | 163 | 62 |
| hard_3 | 53 | 268 | 60 |
| hard_4 | 53 | 53 | 53 |
| hard_5 | 53 | 175 | 59 |

On the easy puzzles and on medium_1, medium_3 to medium_5, and hard_4, every MRV
choice has exactly one legal digit (a forced move). There the path cost equals the
number of empty cells and UCS expands exactly one node per empty cell. The cost model
only changes the result when some cell has several legal digits, as on medium_2 and
the other hard puzzles, where the cost is higher than the number of empty cells.
