import io
import os
import random
import sys
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from main import Board, Game


class BingoTest(unittest.TestCase):
    def setUp(self):
        random.seed(1)

    def test_every_number_can_be_on_a_card(self):
        dealt = set()
        for _ in range(1000):
            for row in Board().board:
                dealt.update(number for number in row if isinstance(number, int))
        self.assertEqual(dealt, set(range(1, 76)))

    def test_free_square_counts(self):
        board = Board()
        for number in list(board.board[2]):
            if isinstance(number, int):
                board.mark_number(number)
        with redirect_stdout(io.StringIO()):
            self.assertTrue(board.check_win())

    def test_new_card_has_not_won(self):
        self.assertFalse(Board().check_win())

    def test_game_ends_with_a_winner(self):
        output = io.StringIO()
        with redirect_stdout(output):
            Game(3).start_game()
        self.assertRegex(output.getvalue(), r"Player [123] wins!")

    def test_a_game_needs_players(self):
        with self.assertRaises(ValueError):
            Game(0)


if __name__ == "__main__":
    unittest.main()
