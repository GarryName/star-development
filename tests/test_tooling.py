import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from star_language.cli import main
from star_language.diagnostics import analyze
from star_language.formatter import format_program
from star_language.interpreter import Interpreter
from star_language.parser import parse


class ToolingTests(unittest.TestCase):
    def test_formatter_preserves_precedence_and_execution(self):
        source = (
            "remember result as (1 + 2) * 3\n"
            'show "result=${result}"\n'
            "if result is greater than 5 AND true\nshow result\notherwise\nshow 0\nend\n"
        )
        formatted = format_program(source)
        output = []
        Interpreter(output.append).execute(parse(formatted))
        self.assertEqual(output, ["result=9", 9])
        self.assertIn("(1 + 2) * 3", formatted)

    def test_formatter_round_trips_collection_change_by(self):
        source = "remember player as {health: 10}\nchange player.health by 5\n"
        formatted = format_program(source)
        self.assertEqual(format_program(formatted), formatted)
        output = []
        Interpreter(output.append).execute(parse(formatted + "show player.health\n"))
        self.assertEqual(output, [15])

    def test_formatter_round_trips_nested_collection_and_try(self):
        source = (
            'remember player as {"display name": "Alex", "bag": [1, 2]}\n'
            'try\nshow player["missing"]\n'
            'handle error as issue\nshow issue.message\nend\n'
        )
        formatted = format_program(source)
        self.assertEqual(format_program(formatted), formatted)
        output = []
        Interpreter(output.append).execute(parse(formatted))
        self.assertIn("no key", output[0])

    def test_static_analysis_reports_unknown_names_and_duplicate_bindings(self):
        diagnostics = analyze(parse("remember value as missing\nremember value as 2\n"))
        self.assertEqual(
            [(diagnostic.severity, diagnostic.code) for diagnostic in diagnostics],
            [("warning", "unknown-name"), ("error", "duplicate-name")],
        )

    def test_static_analysis_warns_about_unknown_action_calls(self):
        diagnostics = analyze(parse("show missing_action()\n"))
        self.assertEqual(
            [(diagnostic.severity, diagnostic.code) for diagnostic in diagnostics],
            [("warning", "unknown-name")],
        )

    def test_static_analysis_checks_nested_action_bodies_and_iteration_scope(self):
        diagnostics = analyze(
            parse(
                "create action outer()\n"
                "create action nested()\n"
                "show missing_value\n"
                "end\n"
                "repeat for each item in [1]\nshow item\nend\n"
                "show item\n"
                "end\n"
            )
        )
        self.assertEqual(
            [(diagnostic.code, diagnostic.message) for diagnostic in diagnostics],
            [
                ("unknown-name", "'missing_value' may be undefined"),
                ("unknown-name", "'item' may be undefined"),
            ],
        )

    def test_static_analysis_knows_function_parameters_and_foreach_bindings(self):
        diagnostics = analyze(
            parse(
                "create action sample(value)\n"
                "repeat for each item in [value]\nshow item\nend\n"
                "end\n"
            )
        )
        self.assertEqual(diagnostics, [])

    def test_cli_format_check_and_write(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "messy.st"
            path.write_text("if true\nshow 1\nend\n", encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                self.assertEqual(main(["fmt", str(path), "--check"]), 1)
            self.assertIn("needs formatting", stderr.getvalue())
            self.assertEqual(main(["fmt", str(path), "--write"]), 0)
            self.assertEqual(path.read_text(encoding="utf-8"), "if true\n    show 1\nend\n")

    def test_cli_static_check_warnings_and_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "check.st"
            path.write_text("show missing\n", encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                self.assertEqual(main(["analyze", str(path)]), 0)
            self.assertIn("warning [unknown-name]", stderr.getvalue())
            path.write_text("remember item as 1\nremember item as 2\n", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main(["check", str(path)]), 1)

    def test_docs_command_generates_standard_library_reference(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(main(["docs"]), 0)
        self.assertIn("## math", output.getvalue())
        self.assertIn("files.read(path)", output.getvalue())

    def test_repl_accepts_multiline_block_and_collection(self):
        from unittest.mock import patch
        output = io.StringIO()
        lines = [
            "remember items as [",
            "1, 2",
            "]",
            "repeat for each item in items",
            "show item",
            "end",
            "exit",
        ]
        with patch("builtins.input", side_effect=lines), contextlib.redirect_stdout(output):
            self.assertEqual(main(["repl"]), 0)
        self.assertIn("1", output.getvalue())
        self.assertIn("2", output.getvalue())
