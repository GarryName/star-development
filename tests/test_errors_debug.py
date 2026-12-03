import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from star_language.cli import main
from star_language.errors import ParseError, RuntimeStarError
from star_language.interpreter import Interpreter
from star_language.parser import parse


class ErrorAndDebugTests(unittest.TestCase):
    def test_try_catches_runtime_error_and_exposes_details(self):
        output = []
        source = (
            "try\n"
            "show 10 / 0\n"
            "handle error as problem\n"
            "show problem.message\n"
            "show problem.line\n"
            "end\n"
        )
        Interpreter(output.append).execute(parse(source))
        self.assertEqual(output, ["Division by zero", 2])

    def test_try_does_not_catch_syntax_or_control_flow_errors(self):
        with self.assertRaises(ParseError):
            parse("try\nshow )\nhandle error\nshow 1\nend\n")

    def test_try_handler_does_not_handle_unrelated_return(self):
        output = []
        Interpreter(output.append).execute(
            parse(
                "create action sample()\n"
                "try\nreturn 5\nhandle error\nshow 9\nend\n"
                "return 6\nend\n"
                "show sample()\n"
            )
        )
        self.assertEqual(output, [5])

    def test_runtime_error_collects_action_frames(self):
        output = []
        interpreter = Interpreter(output.append)
        with self.assertRaises(RuntimeStarError) as caught:
            interpreter.execute(
                parse(
                    "create action inner()\nshow missing\nend\n"
                    "create action outer()\ndo inner()\nend\n"
                    "do outer()\n"
                )
            )
        self.assertEqual([frame[0] for frame in caught.exception.frames], ["inner", "outer"])

    def test_debug_command_traces_and_prints_stack_frames_without_python_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.st"
            path.write_text(
                "create action fail()\nshow missing\nend\ndo fail()\n",
                encoding="utf-8",
            )
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                result = main(["debug", str(path)])
            self.assertEqual(result, 1)
            self.assertIn("[trace]", stderr.getvalue())
            self.assertIn("missing", stderr.getvalue())
            self.assertIn("in fail", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())

    def test_trace_can_be_enabled_with_run_option(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "ok.st"
            path.write_text("show 1\n", encoding="utf-8")
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                self.assertEqual(main(["run", str(path), "--trace"]), 0)
            self.assertIn("Show", stderr.getvalue())
