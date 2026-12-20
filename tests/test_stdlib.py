import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from star_language.errors import RuntimeStarError
from star_language.interpreter import Interpreter
from star_language.parser import parse


class StandardLibraryTests(unittest.TestCase):
    def run_star(self, source: str, root: Path | None = None):
        output = []
        entry = (root / "main.st") if root else None
        Interpreter(
            output.append,
            project_root=root,
            current_file=entry,
        ).execute(parse(source))
        return output

    def test_math_functions(self):
        self.assertEqual(
            self.run_star(
                "use math as m\n"
                "show m.abs(-5)\n"
                "show m.round(2.345, 2)\n"
                "show m.floor(2.9)\n"
                "show m.ceiling(2.1)\n"
                "show m.square(4)\n"
                "show m.min(3, 1, 2)\n"
                "show m.max(3, 1, 2)\n"
            ),
            [5, 2.35, 2, 3, 16, 1, 3],
        )

    def test_random_functions_return_valid_results_without_mutating_input(self):
        output = self.run_star(
            "use random as r\n"
            "remember values as [1, 2, 3]\n"
            "remember chosen as r.choice(values)\n"
            "remember rolled as r.integer(2, 4)\n"
            "remember fraction as r.decimal()\n"
            "remember shuffled as r.shuffle(values)\n"
            "show chosen\nshow rolled\nshow fraction\nshow values\nshow shuffled\n"
        )
        self.assertIn(output[0], [1, 2, 3])
        self.assertIn(output[1], [2, 3, 4])
        self.assertGreaterEqual(output[2], 0)
        self.assertLess(output[2], 1)
        self.assertEqual(output[3], [1, 2, 3])
        self.assertEqual(sorted(output[4]), [1, 2, 3])

    def test_text_functions(self):
        self.assertEqual(
            self.run_star(
                "use text as t\n"
                'show t.length("hello")\n'
                'show t.at("hello", 1)\n'
                'show t.uppercase("hey")\n'
                'show t.lowercase("HEY")\n'
                'show t.contains("hello", "ell")\n'
                'show t.replace("banana", "a", "o")\n'
                'show t.split("a,b", ",")\n'
                'show t.join("-", ["a", "b"])\n'
            ),
            [5, "e", "HEY", "hey", True, "bonono", ["a", "b"], "a-b"],
        )

    def test_text_at_rejects_invalid_indexes(self):
        with self.assertRaisesRegex(RuntimeStarError, "integer index"):
            self.run_star('use text as t\nshow t.at("abc", 1.5)\n')
        with self.assertRaisesRegex(RuntimeStarError, "out of range"):
            self.run_star('use text as t\nshow t.at("abc", 3)\n')

    def test_json_round_trip(self):
        self.assertEqual(
            self.run_star(
                'use json as j\n'
                'remember source as {"name": "Alex", "items": [1, yes, nothing]}\n'
                'remember encoded as j.encode(source)\n'
                'remember decoded as j.parse(encoded)\n'
                'show decoded.name\nshow decoded.items\n'
            ),
            ["Alex", [1, True, None]],
        )

    def test_json_rejects_invalid_input_with_star_error(self):
        with self.assertRaisesRegex(RuntimeStarError, "Invalid JSON"):
            self.run_star('use json as j\nshow j.parse("{")\n')

    def test_json_rejects_non_finite_numbers(self):
        with self.assertRaisesRegex(RuntimeStarError, "Invalid JSON"):
            self.run_star('use json as j\nshow j.parse("1e999")\n')

        large_finite = "9" * 300 + ".0"
        with self.assertRaisesRegex(RuntimeStarError, "Floating-point values must be finite"):
            self.run_star(f"use math as m\nshow m.square({large_finite})\n")

    def test_json_encode_reports_cyclic_collection_error(self):
        with self.assertRaisesRegex(RuntimeStarError, "Value cannot be encoded as JSON"):
            self.run_star(
                "remember values as []\n"
                "add values to values\n"
                "use json as j\n"
                "show j.encode(values)\n"
            )

    def test_collections_functions_return_copies_and_search(self):
        self.assertEqual(
            self.run_star(
                "use collections as c\n"
                "remember values as [3, 1, 2]\n"
                "show c.sort(values)\n"
                "show c.find(values, 2)\n"
                "show c.contains(values, 5)\n"
                "show c.first(values)\n"
                "show c.last(values)\n"
                "show values\n"
            ),
            [[1, 2, 3], 2, False, 3, 2, [3, 1, 2]],
        )

    def test_collection_search_handles_cyclic_values(self):
        self.assertEqual(
            self.run_star(
                "remember left as []\n"
                "remember right as []\n"
                "add left to left\n"
                "add right to right\n"
                "use collections as c\n"
                "show c.find([left], right)\n"
            ),
            [0],
        )

    def test_stdlib_type_and_argument_errors_are_clear(self):
        cases = [
            ('show m.square("x")\n', "expects a number"),
            ("show m.abs()\n", "expects 1 to 1 argument"),
        ]
        for action, message in cases:
            with self.subTest(message=message):
                with self.assertRaisesRegex(RuntimeStarError, message):
                    self.run_star("use math as m\n" + action)

    def test_unknown_module_is_rejected(self):
        with self.assertRaisesRegex(RuntimeStarError, "Unknown STAR standard library module"):
            self.run_star("use mystery as m\n")

    def test_file_module_is_confined_to_project_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "note.txt").write_text("private note", encoding="utf-8")
            output = self.run_star(
                'use files as f\n'
                'show f.exists("note.txt")\n'
                'show f.read("note.txt")\n'
                'do f.write("created.txt", "hello")\n'
                'show f.read("created.txt")\n'
                'show f.list(".")\n',
                root,
            )
            self.assertEqual(output[:3], [True, "private note", "hello"])
            self.assertIn("created.txt", output[3])

    def test_file_module_rejects_path_escape(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(RuntimeStarError, "escapes the STAR project"):
                self.run_star('use files as f\nshow f.exists("../secret")\n', root)

    def test_file_module_blocks_secret_paths_and_hides_them_from_listing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ".env").write_text("API_KEY=not-for-star", encoding="utf-8")
            (root / ".env.backup").write_text("secret", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeStarError, "secret or metadata"):
                self.run_star('use files as f\nshow f.read(".env")\n', root)
            listing = self.run_star('use files as f\nshow f.list(".")\n', root)[0]
            self.assertNotIn(".env", listing)
            self.assertNotIn(".env.backup", listing)

    def test_file_module_requires_project_root_when_directly_invoked(self):
        with self.assertRaisesRegex(RuntimeStarError, "requires a STAR project root"):
            self.run_star('use files as f\nshow f.exists("file.txt")\n')

    def test_time_functions(self):
        output = self.run_star(
            "use time as t\nshow t.date()\nshow t.current_time()\ndo t.wait(0)\n"
        )
        self.assertRegex(output[0], r"\d{4}-\d{2}-\d{2}")
        self.assertRegex(output[1], r"\d{2}:\d{2}:\d{2}")

    def test_console_ask_reads_line_and_reports_eof(self):
        with patch("builtins.input", return_value="stand"):
            self.assertEqual(self.run_star('use console as c\nshow c.ask("Your move: ")\n'), ["stand"])
        with patch("builtins.input", side_effect=EOFError):
            with self.assertRaisesRegex(RuntimeStarError, "No console input"):
                self.run_star("use console as c\nshow c.ask()\n")
        with patch("builtins.input", side_effect=OSError("stdin unavailable")):
            with self.assertRaisesRegex(RuntimeStarError, "Console input failed"):
                self.run_star("use console as c\nshow c.ask()\n")
