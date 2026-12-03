import contextlib
import io
import unittest

from star_language.errors import RuntimeStarError
from star_language.interpreter import Interpreter
from star_language.parser import parse


def execute(source, max_steps=100_000):
    output = []
    Interpreter(output.append, max_steps=max_steps).execute(parse(source))
    return output


class InterpreterTests(unittest.TestCase):
    def test_variables_and_arithmetic(self):
        self.assertEqual(
            execute(
                "remember total as (10 + 20) * 2\n"
                "remember result as 100 / 5\n"
                "set total to total - 10\n"
                "change result by 1\n"
                "remember remainder as 17 % 5\n"
                "show total\nshow result\n"
                "show remainder\n"
            ),
            [50, 21.0, 2],
        )

    def test_conditions_and_boolean_precedence(self):
        self.assertEqual(
            execute(
                "remember score as 60\n"
                "if score is greater than 50 AND NOT false\n"
                "show \"pass\"\notherwise\nshow \"fail\"\nend\n"
                "if score is less than 10 OR score is equal to 60\n"
                "show true\nend\n"
            ),
            ["pass", True],
        )

    def test_fixed_while_until_and_nested_loops(self):
        self.assertEqual(
            execute(
                "remember n as 0\n"
                "repeat (2) times\n"
                "repeat 2 times\n"
                "change n by 1\n"
                "end\n"
                "end\n"
                "repeat while n is less than 5\nchange n by 1\nend\n"
                "repeat until n is equal to 6\nchange n by 1\nend\n"
                "show n\n"
            ),
            [6],
        )

    def test_functions_parameters_returns_and_globals(self):
        self.assertEqual(
            execute(
                "remember total as 0\n"
                "create action add_to_total(value)\n"
                "change total by value\n"
                "return total\n"
                "end\n"
                "remember answer as add_to_total(7)\n"
                "show answer\nshow total\n"
            ),
            [7, 7],
        )

    def test_undefined_variable(self):
        with self.assertRaisesRegex(RuntimeStarError, "Undefined variable"):
            execute("show missing\n")

    def test_division_by_zero(self):
        with self.assertRaisesRegex(RuntimeStarError, "Division by zero"):
            execute("show 4 / 0\n")

    def test_loop_execution_limit(self):
        with self.assertRaisesRegex(RuntimeStarError, "Execution limit"):
            execute("repeat while true\nshow 1\nend\n", max_steps=10)

    def test_incorrect_types(self):
        with self.assertRaisesRegex(RuntimeStarError, "requires numeric"):
            execute('show "text" - 2\n')
        with self.assertRaisesRegex(RuntimeStarError, "must evaluate to a boolean"):
            execute("if 1\nshow 2\nend\n")

    def test_collection_change_by_evaluates_target_once(self):
        self.assertEqual(
            execute(
                "remember calls as 0\n"
                "remember values as [10]\n"
                "create action next_index()\n"
                "change calls by 1\n"
                "return 0\n"
                "end\n"
                "change values[next_index()] by 5\n"
                "show calls\nshow values\n"
            ),
            [1, [15]],
        )

    def test_numeric_overflow_is_reported_as_a_star_runtime_error(self):
        with self.assertRaisesRegex(RuntimeStarError, "outside the supported range"):
            execute("show " + "9" * 400 + " / 1\n")

        large_float = "9" * 300 + ".0"
        with self.assertRaisesRegex(RuntimeStarError, "Floating-point values must be finite"):
            execute(f"show {large_float} * {large_float}\n")

    def test_integer_growth_cannot_escape_python_numeric_limits(self):
        source = "remember value as " + "9" * 3000 + "\nshow value * value\n"
        with self.assertRaisesRegex(RuntimeStarError, "Integer exceeds the supported range"):
            execute(source)

        with self.assertRaisesRegex(RuntimeStarError, "Integer exceeds the supported range"):
            execute("show " + "9" * 4100 + "\n")

    def test_cyclic_collections_render_without_python_tracebacks(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            Interpreter().execute(parse("remember values as []\nadd values to values\nshow values\n"))
        self.assertEqual(stdout.getvalue(), '["<cycle>"]\n')

    def test_cyclic_collection_interpolation_is_bounded(self):
        self.assertEqual(
            execute(
                'remember values as []\n'
                'add values to values\n'
                'show "${values}"\n'
            ),
            ["[<cycle>]"],
        )

    def test_action_without_return_yields_null(self):
        self.assertEqual(execute("create action empty\nend\nshow empty()\n"), [None])

    def test_all_comparison_phrases(self):
        self.assertEqual(
            execute(
                "show 2 is equal to 2\n"
                "show 2 is not equal to 3\n"
                "show 3 is greater than 2\n"
                "show 2 is less than 3\n"
                "show 2 is greater than or equal to 2\n"
                "show 2 is less than or equal to 2\n"
            ),
            [True, True, True, True, True, True],
        )
