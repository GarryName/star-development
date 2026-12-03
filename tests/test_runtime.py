import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from star_language.cli import main
from star_language.errors import RuntimeStarError
from star_language.interpreter import Interpreter
from star_language.parser import parse
from star_language.runtime import Environment


class RuntimeAndCliTests(unittest.TestCase):
    def test_environment_undefined_name_is_reported(self):
        with self.assertRaisesRegex(RuntimeStarError, "Undefined variable"):
            Environment().get("unknown", 4, 2)

    def test_cli_check_and_run_exit_codes(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.st"
            path.write_text('show "ok"\n', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(["check", str(path)]), 0)
            self.assertIn("Syntax OK", output.getvalue())
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main([str(path)]), 0)
            self.assertEqual(output.getvalue().strip(), "ok")

    def test_cli_executes_relative_imports_from_entry_file_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "math.st").write_text(
                "create action square(value)\nreturn value * value\nend\n",
                encoding="utf-8",
            )
            path = root / "main.st"
            path.write_text('use "math.st" as math\nshow math.square(4)\n', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main([str(path)]), 0)
            self.assertEqual(output.getvalue().strip(), "16")

    def test_cli_prints_booleans_null_and_collections_as_star_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "values.st"
            path.write_text('show true\nshow null\nshow ["a", false]\n', encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main([str(path)]), 0)
            self.assertEqual(output.getvalue().splitlines(), ["true", "null", '["a",false]'])

    def test_cli_file_not_found_and_syntax_error_codes(self):
        error = io.StringIO()
        with contextlib.redirect_stderr(error):
            self.assertEqual(main(["missing.st"]), 2)
        self.assertIn("file not found", error.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.st"
            path.write_text("show )\n", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["check", str(path)]), 1)

    def test_cli_repl_starts_and_exits(self):
        output = io.StringIO()
        with patch("builtins.input", side_effect=EOFError), contextlib.redirect_stdout(output):
            self.assertEqual(main(["repl"]), 0)
        self.assertIn("REPL", output.getvalue())

    def test_functions_return_without_value_as_none(self):
        results = []
        interpreter = Interpreter(results.append)
        interpreter.execute(parse("create action empty\nend\ndo empty\n"))
        self.assertEqual(results, [])
