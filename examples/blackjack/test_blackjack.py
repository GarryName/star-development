from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from star_language.interpreter import Interpreter
from star_language.parser import parse


PROJECT = Path(__file__).resolve().parent


class BlackjackTests(unittest.TestCase):
    def run_game(self, responses: list[str], deal_order=None):
        output: list[object] = []
        with tempfile.TemporaryDirectory() as temporary:
            project = Path(temporary)
            shutil.copy(PROJECT / "main.st", project / "main.st")
            shutil.copytree(PROJECT / "modules", project / "modules")
            source = (project / "main.st").read_text(encoding="utf-8")

            def arrange_deck(deck):
                requested = deal_order or [
                    ("K", "spades"),
                    ("10", "spades"),
                    ("Q", "spades"),
                    ("6", "spades"),
                    ("10", "hearts"),
                ]
                ordered = [
                    next(card for card in deck if card["rank"] == rank and card["suit"] == suit)
                    for rank, suit in requested
                ]
                deck[:] = ordered + [card for card in deck if card not in ordered]

            with patch("builtins.input", side_effect=responses), patch(
                "star_language.stdlib.random.shuffle", side_effect=arrange_deck
            ):
                Interpreter(
                    output.append,
                    project_root=project,
                    current_file=project / "main.st",
                ).execute(parse(source))
        return output

    def test_round_with_safe_stand_and_dealer_bust(self):
        output = self.run_game(["10", "s", "n"])
        rendered = "\n".join(str(line) for line in output)
        self.assertIn("You win!", rendered)
        self.assertIn("1 rounds, 1 wins, 0 losses, 0 pushes.", rendered)
        self.assertIn("Final balance: 110", rendered)

    def test_invalid_bet_is_handled_and_game_runs(self):
        output = self.run_game(["not-a-number", "s", "n"])
        rendered = "\n".join(str(line) for line in output)
        self.assertIn("Invalid bet", rendered)
        self.assertIn("Session summary:", rendered)

    def test_natural_blackjack_gets_three_to_two_payout(self):
        output = self.run_game(
            ["10", "n"],
            [("A", "spades"), ("K", "spades"), ("9", "spades"), ("8", "spades")],
        )
        rendered = "\n".join(str(line) for line in output)
        self.assertIn("Blackjack! You win 3:2.", rendered)
        self.assertIn("Final balance: 115", rendered)

    def test_natural_blackjack_beats_dealers_non_natural_21(self):
        output = self.run_game(
            ["10", "n"],
            [
                ("A", "spades"),
                ("K", "spades"),
                ("7", "spades"),
                ("7", "hearts"),
                ("7", "diamonds"),
            ],
        )
        rendered = "\n".join(str(line) for line in output)
        self.assertIn("Blackjack! You win 3:2.", rendered)
        self.assertIn("Final balance: 115", rendered)

    def test_dealer_module_soft_ace_scoring(self):
        output: list[object] = []
        source = (
            'use "modules/dealer.st" as dealer\n'
            'remember hand as ['
            '{rank: "A", suit: "hearts", value: 11, ace: true}, '
            '{rank: "9", suit: "clubs", value: 9, ace: false}, '
            '{rank: "5", suit: "spades", value: 5, ace: false}'
            ']\n'
            'show dealer.hand_value(hand)\n'
        )
        Interpreter(
            output.append,
            project_root=PROJECT,
            current_file=PROJECT / "main.st",
        ).execute(parse(source))
        self.assertEqual(output, [15])


if __name__ == "__main__":
    if str(PROJECT.parents[1]) not in sys.path:
        sys.path.insert(0, str(PROJECT.parents[1]))
    unittest.main()
