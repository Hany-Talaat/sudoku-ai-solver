import json
from pathlib import Path


DATA_DIR = Path(__file__).parent / "data"


def load_puzzle(puzzle_id: str):
    """Load a puzzle by its ID."""

    for file_name in ("puzzles_9x9.json", "puzzles_4x4.json"):
        data_file = DATA_DIR / file_name

        with open(data_file, "r", encoding="utf-8") as file:
            puzzles = json.load(file)

        for puzzle in puzzles:
            if puzzle["id"] == puzzle_id:
                return tuple(tuple(row) for row in puzzle["board"])

    raise ValueError(f"Puzzle with ID '{puzzle_id}' not found")