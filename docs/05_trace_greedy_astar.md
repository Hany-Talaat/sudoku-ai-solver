# Phase 5: Greedy and A* trace

## Test board (4x4), cell strategy: first empty

```
1 . | 3 .
3 . | . .
---------
2 1 | 4 3
4 3 | . 1
```

Rules:
- Step cost = number of legal digits in the chosen cell.
- Greedy: h = h2, priority `(h2, -h3, counter)`.
- A*: h = h1, priority `(f, h, -h3, counter)`.
- Goal test at pop time. Children are created in increasing digit order; `counter` is the node number.

## Greedy (h2)

| Node | Parent | Action (r,c,d) | g | h | f | h3 |
|---|---|---|---|---|---|---|
| n0 | - | root | 0 | 11 | 11 | 1 |
| n1 | n0 | (0, 1, 2) | 2 | 7 | 9 | 3 |
| n2 | n0 | (0, 1, 4) | 2 | 7 | 9 | 3 |
| n3 | n1 | (0, 3, 4) | 3 | 5 | 8 | 3 |
| n4 | n3 | (1, 1, 4) | 4 | 4 | 8 | 2 |
| n5 | n4 | (1, 2, 1) | 6 | 2 | 8 | 2 |
| n6 | n4 | (1, 2, 2) | 6 | 0 | 6 | 0 |
| n7 | n5 | (1, 3, 2) | 7 | 1 | 8 | 1 |
| n8 | n7 | (3, 2, 2) | 8 | 0 | 8 | 0 |

| Step | Popped | Expansion | Frontier after the step (next to pop first) | Visited |
|---|---|---|---|---|
| 1 | n0 (g=0, h=11, h3=1) | cell (0, 1), candidates [2, 4], step cost 2 | n1 (g=2, h=7, h3=3)<br>n2 (g=2, h=7, h3=3) | n0..n2 |
| 2 | n1 (g=2, h=7, h3=3) | cell (0, 3), candidates [4], step cost 1 | n3 (g=3, h=5, h3=3)<br>n2 (g=2, h=7, h3=3) | n0..n3 |
| 3 | n3 (g=3, h=5, h3=3) | cell (1, 1), candidates [4], step cost 1 | n4 (g=4, h=4, h3=2)<br>n2 (g=2, h=7, h3=3) | n0..n4 |
| 4 | n4 (g=4, h=4, h3=2) | cell (1, 2), candidates [1, 2], step cost 2 | n6 (g=6, h=0, h3=0)<br>n5 (g=6, h=2, h3=2)<br>n2 (g=2, h=7, h3=3) | n0..n6 |
| 5 | n6 (g=6, h=0, h3=0) | cell (1, 3), candidates [] → **dead end** | n5 (g=6, h=2, h3=2)<br>n2 (g=2, h=7, h3=3) | n0..n6 |
| 6 | n5 (g=6, h=2, h3=2) | cell (1, 3), candidates [2], step cost 1 | n7 (g=7, h=1, h3=1)<br>n2 (g=2, h=7, h3=3) | n0..n7 |
| 7 | n7 (g=7, h=1, h3=1) | cell (3, 2), candidates [2], step cost 1 | n8 (g=8, h=0, h3=0)<br>n2 (g=2, h=7, h3=3) | n0..n8 |
| 8 | n8 (g=8, h=0, h3=0) | goal | - | n0..n8 |

Solution path: n0 → n1 → n3 → n4 → n5 → n7 → n8, **cost 8**.

```
1 2 | 3 4
3 4 | 1 2
---------
2 1 | 4 3
4 3 | 2 1
```

## A* (h1)

| Node | Parent | Action (r,c,d) | g | h | f | h3 |
|---|---|---|---|---|---|---|
| n0 | - | root | 0 | 6 | 6 | 1 |
| n1 | n0 | (0, 1, 2) | 2 | 5 | 7 | 3 |
| n2 | n0 | (0, 1, 4) | 2 | 5 | 7 | 3 |
| n3 | n1 | (0, 3, 4) | 3 | 4 | 7 | 3 |
| n4 | n3 | (1, 1, 4) | 4 | 3 | 7 | 2 |
| n5 | n4 | (1, 2, 1) | 6 | 2 | 8 | 2 |
| n6 | n4 | (1, 2, 2) | 6 | 2 | 8 | 0 |
| n7 | n2 | (0, 3, 2) | 3 | 4 | 7 | 4 |
| n8 | n7 | (1, 1, 2) | 4 | 3 | 7 | 3 |
| n9 | n8 | (1, 2, 1) | 5 | 2 | 7 | 2 |
| n10 | n9 | (1, 3, 4) | 6 | 1 | 7 | 1 |
| n11 | n10 | (3, 2, 2) | 7 | 0 | 7 | 0 |

| Step | Popped | Expansion | Frontier after the step (next to pop first) | Visited |
|---|---|---|---|---|
| 1 | n0 (g=0, h=6, f=6, h3=1) | cell (0, 1), candidates [2, 4], step cost 2 | n1 (g=2, h=5, f=7, h3=3)<br>n2 (g=2, h=5, f=7, h3=3) | n0..n2 |
| 2 | n1 (g=2, h=5, f=7, h3=3) | cell (0, 3), candidates [4], step cost 1 | n3 (g=3, h=4, f=7, h3=3)<br>n2 (g=2, h=5, f=7, h3=3) | n0..n3 |
| 3 | n3 (g=3, h=4, f=7, h3=3) | cell (1, 1), candidates [4], step cost 1 | n4 (g=4, h=3, f=7, h3=2)<br>n2 (g=2, h=5, f=7, h3=3) | n0..n4 |
| 4 | n4 (g=4, h=3, f=7, h3=2) | cell (1, 2), candidates [1, 2], step cost 2 | n2 (g=2, h=5, f=7, h3=3)<br>n5 (g=6, h=2, f=8, h3=2)<br>n6 (g=6, h=2, f=8, h3=0) | n0..n6 |
| 5 | n2 (g=2, h=5, f=7, h3=3) | cell (0, 3), candidates [2], step cost 1 | n7 (g=3, h=4, f=7, h3=4)<br>n5 (g=6, h=2, f=8, h3=2)<br>n6 (g=6, h=2, f=8, h3=0) | n0..n7 |
| 6 | n7 (g=3, h=4, f=7, h3=4) | cell (1, 1), candidates [2], step cost 1 | n8 (g=4, h=3, f=7, h3=3)<br>n5 (g=6, h=2, f=8, h3=2)<br>n6 (g=6, h=2, f=8, h3=0) | n0..n8 |
| 7 | n8 (g=4, h=3, f=7, h3=3) | cell (1, 2), candidates [1], step cost 1 | n9 (g=5, h=2, f=7, h3=2)<br>n5 (g=6, h=2, f=8, h3=2)<br>n6 (g=6, h=2, f=8, h3=0) | n0..n9 |
| 8 | n9 (g=5, h=2, f=7, h3=2) | cell (1, 3), candidates [4], step cost 1 | n10 (g=6, h=1, f=7, h3=1)<br>n5 (g=6, h=2, f=8, h3=2)<br>n6 (g=6, h=2, f=8, h3=0) | n0..n10 |
| 9 | n10 (g=6, h=1, f=7, h3=1) | cell (3, 2), candidates [2], step cost 1 | n11 (g=7, h=0, f=7, h3=0)<br>n5 (g=6, h=2, f=8, h3=2)<br>n6 (g=6, h=2, f=8, h3=0) | n0..n11 |
| 10 | n11 (g=7, h=0, f=7, h3=0) | goal | - | n0..n11 |

Solution path: n0 → n2 → n7 → n8 → n9 → n10 → n11, **cost 7**.

```
1 4 | 3 2
3 2 | 1 4
---------
2 1 | 4 3
4 3 | 2 1
```

## Why h2 misleads here

At Greedy step 5, n6 has h2 = 0 but it is **not** a goal: its only empty cell has no candidates, so it
adds 0 to the sum. Greedy expands it first because it looks finished, and finds a dead end.

## Comparison

| | Nodes expanded | Nodes generated | Solution cost |
|---|---|---|---|
| Greedy (h2) | 7 | 9 | 8 |
| A* (h1) | 9 | 12 | 7 |

This board has two solutions. Greedy looks only at h, so it takes the branch that *looks* closest
and pays more. A* also counts the cost already paid, so it returns the cheapest solution.

## Verdict

| Algorithm | Complete? | Optimal? | Reason |
|---|---|---|---|
| Greedy | Yes with a visited set (guide). Here the tree is finite and acyclic, so it also finishes without one if there is no node limit. | No | Ignores g; this board is a counterexample. |
| A* | Yes | Yes with h1 | h1 is admissible and consistent; goal test at pop. |

## Notes on this project's search tree

- The cell strategy fixes one cell per board and siblings differ in that cell, so the same board is
  never generated twice. The visited set never removes anything (`duplicates_skipped = 0`).
- A puzzle with a unique solution has only one goal path for a given cell strategy, so every
  algorithm returns the same cost. Algorithms then differ in nodes expanded, not in solution cost.
  Optimality is only visible on boards with several solutions, like this one.
