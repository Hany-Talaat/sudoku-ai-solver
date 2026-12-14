import unittest

from src.puzzles.generator import (
    generate_full_board,
    count_solutions,
    generate_puzzle,
    generate_puzzle_set,
    generate_puzzles_4x4,
)

from src.puzzles.loader import load_puzzle

from src.core.state import (
    empty_cells,
    is_consistent,
    is_goal,
)


class TestSudokuGenerator(unittest.TestCase):

    def test_generate_full_board_9x9(self):
        board = generate_full_board(9, seed=42)

        self.assertEqual(len(board), 9)
        self.assertTrue(is_goal(board))

    def test_generate_full_board_4x4(self):
        board = generate_full_board(4, seed=42)

        self.assertEqual(len(board), 4)
        self.assertTrue(is_goal(board))

    def test_count_solutions(self):
        board = generate_full_board(4, seed=42)

        self.assertEqual(count_solutions(board), 1)

    def test_generate_puzzle_unique_solution(self):
        board = generate_full_board(4, seed=42)
        puzzle = generate_puzzle(board, 6, seed=42)

        self.assertEqual(len(empty_cells(puzzle)), 6)
        self.assertEqual(count_solutions(puzzle), 1)

    def test_generate_puzzle_set(self):
        puzzles = generate_puzzle_set()

        self.assertEqual(len(puzzles), 15)

        for puzzle in puzzles:
            board = tuple(tuple(row) for row in puzzle["board"])

            self.assertTrue(is_consistent(board))
            self.assertEqual(count_solutions(board), 1)

    def test_generate_puzzles_4x4(self):
        puzzles = generate_puzzles_4x4()

        self.assertEqual(len(puzzles), 5)

        for puzzle in puzzles:
            board = tuple(tuple(row) for row in puzzle["board"])

            self.assertEqual(len(board), 4)
            self.assertEqual(len(empty_cells(board)), 6)
            self.assertEqual(count_solutions(board), 1)

    def test_load_9x9_puzzle(self):
        board = load_puzzle("easy_1")

        self.assertEqual(len(board), 9)
        self.assertEqual(len(empty_cells(board)), 35)

    def test_load_4x4_puzzle(self):
        board = load_puzzle("4x4_1")

        self.assertEqual(len(board), 4)
        self.assertEqual(len(empty_cells(board)), 6)


if __name__ == "__main__":
    unittest.main()