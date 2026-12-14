# Phase 5: Admissibility of the heuristics

Cost model: placing a digit in a cell with k legal digits costs k (k >= 1).
`h*(n)` is the cheapest true cost from board n to a solution, computed by exhaustive search
in the tree of the stated cell strategy.

## h1 = number of empty cells: admissible and consistent

- **Admissible:** each of the h1 empty cells needs one placement, and each placement costs at least 1.
  So h*(n) >= h1(n).
- **Consistent:** one placement gives h1(n') = h1(n) - 1 and costs k >= 1,
  so h1(n) <= k + h1(n'). At a goal h1 = 0.

## h2 = sum of candidate counts: not admissible

Along any solution path, the k paid for a cell is its candidate count *at the time it is filled*.
Filling other cells can only remove candidates, so k <= its count now. Adding over all empty cells:
h*(n) <= h2(n) on every solvable board. So h2 is an **upper** bound: whenever some count shrinks
on the way, h2 overestimates.

## h3 = number of cells with one candidate: tie-breaker only

It measures how constrained a board is, not the remaining cost, so it is only used to order
nodes with equal priority.

## Table

| Board | Strategy | h1 | h2 | h3 | h* | h1 <= h*? | h2 <= h*? |
|---|---|---|---|---|---|---|---|
| trace board | first_empty | 6 | 11 | 1 | 7 | yes | **NO** |
| trace board + (0,1,2) | first_empty | 5 | 7 | 3 | 6 | yes | **NO** |
| trace board + (0,1,4) | first_empty | 5 | 7 | 3 | 5 | yes | **NO** |
| 4x4_1 | mrv | 6 | 8 | 4 | 6 | yes | **NO** |
| 4x4_2 | mrv | 6 | 6 | 6 | 6 | yes | yes |
| 4x4_3 | mrv | 6 | 8 | 4 | 6 | yes | **NO** |
| easy_1 | mrv | 35 | 59 | 17 | 35 | yes | **NO** |
| medium_2 | mrv | 45 | 127 | 5 | 46 | yes | **NO** |
| hard_1 | mrv | 53 | 190 | 0 | 57 | yes | **NO** |

## A board where h2 fails

```
1 . | 3 .
3 . | . .
---------
2 1 | 4 3
4 3 | . 1
```

h1 = 6, h2 = 11, but the cheapest solution (first empty) costs h* = 7.
Since h2 = 11 > 7, h2 is not admissible.
