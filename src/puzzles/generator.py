
import random
import json
from pathlib import Path

from src.core.state import (
    Board,
    empty_board,
    empty_cells,
    legal_digits,
    apply,
    is_consistent,
    is_goal,
)


def generate_full_board(n: int = 9, seed: int | None = None) -> Board:
    """Generate a complete valid Sudoku board using randomized backtracking."""

    rng = random.Random(seed)
    board = empty_board(n)

    def backtrack(current_board: Board) -> Board | None:

        cells = empty_cells(current_board)

        if not cells:
            return current_board

        r, c = cells[0]

        candidates = list(legal_digits(current_board, r, c))
        rng.shuffle(candidates)

        for digit in candidates:
            new_board = apply(current_board, (r, c, digit))

            result = backtrack(new_board)

            if result is not None:
                return result

        return None

    result = backtrack(board)

    if result is None:
        raise RuntimeError("Failed to generate a Sudoku board")

    return result



def count_solutions(board: Board, limit: int = 2) -> int:
    """Count Sudoku solutions, stopping once the limit is reached."""

    if limit < 1:
        raise ValueError("limit must be at least 1")

    if not is_consistent(board):
        return 0

    solutions = 0

    def backtrack(current_board: Board) -> None:
        nonlocal solutions

        if solutions >= limit:
            return

        cells = empty_cells(current_board)

        if not cells:
            solutions += 1
            return

        # Choose the empty cell with the fewest legal candidates
        best_cell = None
        best_candidates = None

        for r, c in cells:
            candidates = legal_digits(current_board, r, c)

            if not candidates:
                return

            if best_candidates is None or len(candidates) < len(best_candidates):
                best_cell = (r, c)
                best_candidates = candidates

        r, c = best_cell

        for digit in best_candidates:
            new_board = apply(current_board, (r, c, digit))
            backtrack(new_board)

            if solutions >= limit:
                return

    backtrack(board)
    return solutions



def generate_puzzle(
    full_board: Board,
    target_empty: int,
    seed: int | None = None,
) -> Board:
    """Remove cells while preserving exactly one solution."""

    if not is_goal(full_board):
        raise ValueError("Input must be a complete valid Sudoku board")

    n = len(full_board)

    if not 0 <= target_empty <= n * n:
        raise ValueError("Invalid target_empty value")

    rng = random.Random(seed)

    puzzle = [list(row) for row in full_board]

    cells = [(r, c) for r in range(n) for c in range(n)]
    rng.shuffle(cells)

    removed = 0

    for r, c in cells:

        if removed >= target_empty:
            break

        original_digit = puzzle[r][c]

        puzzle[r][c] = 0

        candidate = tuple(tuple(row) for row in puzzle)

        if count_solutions(candidate, limit=2) == 1:
            removed += 1
        else:
            puzzle[r][c] = original_digit

    return tuple(tuple(row) for row in puzzle)

    
def generate_puzzle_set():
    """Generate 5 puzzles for each difficulty level."""

    difficulties = {
        "easy": 35,
        "medium": 45,
        "hard": 53,
    }

    puzzles = []

    for difficulty, target_empty in difficulties.items():
        for i in range(5):
            seed = 42 + len(puzzles)

            full_board = generate_full_board(9, seed=seed)

            puzzle = generate_puzzle(
                full_board,
                target_empty,
                seed=seed,
            )

            puzzles.append({
                "id": f"{difficulty}_{i + 1}",
                "difficulty": difficulty,
                "board": [list(row) for row in puzzle],
            })

    return puzzles

def save_puzzles_9x9():
    """Save generated 9x9 puzzles to a JSON file."""

    puzzles = generate_puzzle_set()

    output_dir = Path(__file__).parent / "data"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "puzzles_9x9.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(puzzles, file, indent=4)

    print(f"Saved {len(puzzles)} puzzles to {output_file}")

def generate_puzzles_4x4():
    """Generate 5 unique-solution 4x4 puzzles."""

    puzzles = []

    for i in range(5):
        seed = 100 + i

        full_board = generate_full_board(4, seed=seed)

        puzzle = generate_puzzle(
            full_board,
            target_empty=6,
            seed=seed,
        )

        puzzles.append({
            "id": f"4x4_{i + 1}",
            "board": [list(row) for row in puzzle],
        })

    return puzzles

def save_puzzles_4x4():
    """Save generated 4x4 puzzles to a JSON file."""

    puzzles = generate_puzzles_4x4()

    output_dir = Path(__file__).parent / "data"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "puzzles_4x4.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(puzzles, file, indent=4)

    print(f"Saved {len(puzzles)} puzzles to {output_file}")