import unittest

from star_language.errors import ParseError, RuntimeStarError
from star_language.formatter import format_program
from star_language.interpreter import Interpreter
from star_language.parser import parse


def run(source):
    output = []
    Interpreter(output.append).execute(parse(source))
    return output


class LanguageV04Tests(unittest.TestCase):
    def test_nothing_values_and_bare_return(self):
        self.assertEqual(
            run("remember value as nothing\nshow value\ncreate action empty()\nreturn\nend\nshow empty()\n"),
            [None, None],
        )

    def test_optional_parameters_and_defaults_can_reference_earlier_parameters(self):
        self.assertEqual(
            run(
                'create action greet(name as "World", greeting as "Hello")\n'
                'return greeting + ", " + name\n'
                'end\n'
                'show greet()\n'
                'show greet("STAR")\n'
                'show greet("STAR", "Welcome")\n'
                'create action combine(a, b as a + 1)\nreturn b\nend\n'
                'show combine(4)\n'
            ),
            ["Hello, World", "Hello, STAR", "Welcome, STAR", 5],
        )

    def test_required_argument_must_precede_optional_arguments(self):
        with self.assertRaisesRegex(ParseError, "Required parameters must precede"):
            parse("create action invalid(a as 1, b)\nend\n")

    def test_recursion(self):
        self.assertEqual(
            run(
                "create action factorial(n)\n"
                "if n is equal to 0\nreturn 1\nend\n"
                "return n * factorial(n - 1)\n"
                "end\n"
                "show factorial(6)\n"
            ),
            [720],
        )

    def test_loop_stop_and_continue(self):
        self.assertEqual(
            run(
                "remember total as 0\n"
                "repeat (10) times\n"
                "change total by 1\n"
                "if total is equal to 3\ncontinue repeating\nend\n"
                "if total is equal to 6\nstop repeating\nend\n"
                "show total\n"
                "end\n"
                "show total\n"
            ),
            [1, 2, 4, 5, 6],
        )

    def test_nested_loop_control_only_affects_innermost_loop(self):
        self.assertEqual(
            run(
                "remember total as 0\n"
                "repeat (2) times\n"
                "repeat (3) times\n"
                "stop repeating\n"
                "change total by 100\n"
                "end\n"
                "change total by 1\n"
                "end\n"
                "show total\n"
            ),
            [2],
        )

    def test_loop_control_outside_loop_is_error(self):
        with self.assertRaisesRegex(RuntimeStarError, "only be used inside a loop"):
            run("stop repeating\n")

    def test_interpolation_supports_expressions_and_nothing_and_booleans(self):
        self.assertEqual(
            run(
                'remember name as "Ada"\n'
                'remember score as 20\n'
                'show "Hi ${name}, next=${score + 1}, active=${yes}, value=${nothing}"\n'
            ),
            ["Hi Ada, next=21, active=yes, value=nothing"],
        )

    def test_interpolation_supports_shorthand_variables_and_literal_dollars(self):
        self.assertEqual(
            run(
                'remember name as "Ada"\n'
                "remember score as 20\n"
                'show "$name, you passed with $score!"\n'
                'show "$5 stays literal; total: $${score}"\n'
            ),
            ["Ada, you passed with 20!", "$5 stays literal; total: $20"],
        )

    def test_formatter_uses_shorthand_when_unambiguous(self):
        self.assertEqual(format_program('show "${name}"\n'), 'show "$name"\n')
        self.assertEqual(format_program('show "${name}suffix"\n'), 'show "${name}suffix"\n')
        self.assertEqual(
            format_program('show "$${name}"\n'),
            'show "$$name"\n',
        )

    def test_interpolation_accepts_nested_collection_expression(self):
        self.assertEqual(
            run("show '${{name: \"Ada\"}[\"name\"]}'\n"),
            ["Ada"],
        )

    def test_interpolation_rejects_empty_or_unclosed_expressions(self):
        for source, expected in [
            ('show "${}"\n', "cannot be empty"),
            ('show "${score"\n', "Unterminated string interpolation"),
        ]:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ParseError, expected):
                    parse(source)

    def test_block_local_declarations_do_not_escape_action_call(self):
        self.assertEqual(
            run(
                "create action local_value()\n"
                "remember inside as 3\n"
                "return inside\n"
                "end\n"
                "show local_value()\n"
            ),
            [3],
        )

    def test_boolean_operators_short_circuit(self):
        self.assertEqual(
            run(
                'remember value as 0\n'
                'if no AND (1 / 0 is equal to 0)\nshow 1\nend\n'
                'if yes OR (1 / 0 is equal to 0)\nshow 2\nend\n'
            ),
            [2],
        )
