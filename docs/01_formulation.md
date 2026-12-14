# Phase 1: Sudoku Problem Formulation

## 1\. Problem description

Sudoku is a search and constraint-satisfaction problem. The agent fills a grid of size N x N (N \= 9 for the game, N \= 4 for small tests and for BFS/UCS) with digits 1..N. The grid is divided into N boxes of size sqrt(N) x sqrt(N) (3x3 boxes for N \= 9, 2x2 boxes for N \= 4). Some cells are given, the rest are empty. The agent must fill every empty cell so that each row, each column and each box contains each digit exactly once.

**Board size is a parameter.** Supported sizes: 4 and 9\. All helper functions infer the size from the board itself.

## 2\. The five parts of the formulation

| Part | Definition |
| :---- | :---- |
| **State** | The board: a tuple of tuples of integers. `0` means an empty cell, `1..N` is a placed digit. Immutable and hashable, so it can be stored in a visited set. |
| **Initial state** | The puzzle with its given digits. Given digits never change, because actions only fill empty cells. |
| **Actions** | `(r, c, d)`: put digit `d` in the empty cell `(r, c)`, allowed only if `d` is not already in that row, column or box. |
| **Transition model** | `apply(board, (r, c, d))` returns a **new** board identical to the old one except that cell `(r, c)` now holds `d`. The old board is never modified. |
| **Goal test** | No zeros are left, and every row, column and box contains each digit `1..N` exactly once. |
| **Path cost** | Placing a digit in a cell that had **k** legal digits costs **k**. A forced move (k \= 1\) costs 1, a risky move (k \> 1\) costs more. See section 5\. |

## 3\. State representation (Python)

```py
Board  = tuple[tuple[int, ...], ...]   # 0 = empty
Cell   = tuple[int, int]               # (row, col)
Action = tuple[int, int, int]          # (row, col, digit)
```

Why a tuple of tuples:

- **Immutable**: a search node can never be corrupted by another branch.  
- **Hashable**: boards can go in a `set` (visited set) and be used as dict keys.  
- **Cheap copy of one cell**: `apply` rebuilds only the changed row.

Example 4x4 board (rows top to bottom):

```py
((0, 0, 3, 4),
 (3, 4, 1, 2),
 (0, 1, 4, 3),
 (4, 3, 2, 1))
```

## 4\. Helper functions (`src/core/state.py`)

| Function | Purpose |
| :---- | :---- |
| `legal_digits(board, r, c)` | Digits allowed in cell `(r, c)`, in increasing order. `()` if the cell is filled or has no legal digit. |
| `empty_cells(board)` | All empty cells in row-major order. |
| `apply(board, action)` | Transition: returns a new board. Raises `ValueError` for an illegal action, so an illegal move can never create a state. |
| `is_consistent(board)` | True if no row, column or box has a repeated digit. Empty cells are ignored, so partial boards can be consistent. |
| `is_goal(board)` | Goal test: full board and consistent. |

Extra helpers used by later phases: `make_board`, `empty_board`, `from_string`, `to_string`, `format_board`, `legal_actions`, `is_dead_end`, and geometry helpers (`box_index`, `box_cells`, `peers`).

## 5\. Path cost (cost model)

Placing a digit in a cell with `k` legal digits costs `k`.

- Forced moves cost 1\. Risky moves cost more.  
- Without this model every solution would have the same cost (the number of empty cells), and UCS would behave exactly like BFS. With it, UCS prefers paths that go through forced moves, so it behaves differently from BFS.  
- The model is implemented in `src/core/cost.py` in Phase 4\. Phase 1 only fixes the definition.

## 6\. Two separate decisions

Sudoku is **commutative**: the order in which cells are filled does not change the final answer. So the search makes two independent choices:

1. **Cell strategy** chooses *which empty cell* to fill next: the first empty cell, or **MRV** (the empty cell with the fewest legal digits). This is the "how the AI chooses where to start" part.  
2. **Search algorithm** chooses *which partial board to expand next*: BFS, DFS, UCS, Greedy or A\*.

## 7\. Mistakes (dead ends)

A mistake is a **dead end**: an empty cell that has no legal digit (`is_dead_end(board)`). The search then backtracks. The interface shows the dead cell in red, outlines the cells that block it (the culprits), and then shows the undo in orange.

## 8\. State space example (4x4, 3 empty cells)

![State space](01_state_space.png)

Puzzle (`0` \= empty): `0034 3412 0143 4321`.

- Root `S0`, first empty cell `(0,0)`, legal digits `{1, 2}`, so two children.  
- Child `place (0,0)=1` continues: `(0,1)=2`, then `(2,0)=2`, reaching the goal.  
- Child `place (0,0)=2` is a **dead end**: cell `(0,1)` has no legal digit (row and box block 2, 3, 4 and the column blocks 1).  
- Total: 5 states, 1 dead end, 1 solution.  
- With MRV the root would first pick a cell with 1 candidate, for example `(0,1)`, and avoid the dead end.

## 9\. Left out on purpose

**Board symmetry and digit relabeling are ignored.** Sudoku boards that differ only by swapping rows inside a band, swapping bands, transposing, or renaming digits are equivalent, and a smarter solver could treat them as one state.

This is **safe** because ignoring the symmetries only makes the search space larger (the same board may be reached in several equivalent forms); it never removes a solution and never produces a wrong answer. The goal test and the legal-move rule are unchanged.

## 10\. Constraints (recap)

- **Row, column and box constraints:** each digit `1..N` at most once per group (exactly once in a goal state).  
- **Fixed cells:** given digits never change (actions only fill empty cells).  
- **Domain:** only digits `1..N` can be placed.

&nbsp;