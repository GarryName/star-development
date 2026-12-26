import unittest

from star_language.ast_nodes import If, Repeat, FunctionDef
from star_language.errors import ParseError
from star_language.parser import parse


class ParserTests(unittest.TestCase):
    def test_parses_nested_blocks_and_all_loop_modes(self):
        program = parse(
            "if true\n"
            "repeat (2) times\n"
            "repeat while false\n"
            "show 1\n"
            "end\n"
            "end\n"
            "otherwise\n"
            "repeat until true\n"
            "show 2\n"
            "end\n"
            "end\n"
        )
        self.assertIsInstance(program[0], If)
        self.assertEqual(program[0].then_body[0].mode, "times")
        self.assertEqual(program[0].then_body[0].body[0].mode, "while")
        self.assertEqual(program[0].otherwise_body[0].mode, "until")

    def test_parses_function_parameters_and_calls(self):
        program = parse("create action add(a, b)\nreturn a + b\nend\nshow add(2, 3)\n")
        self.assertIsInstance(program[0], FunctionDef)
        self.assertEqual(program[0].parameters, ["a", "b"])

    def test_rejects_missing_block_end_with_location(self):
        with self.assertRaisesRegex(ParseError, "Missing 'end' for if started at line 1, column 1"):
            parse("if true\nshow 1\n")

    def test_rejects_unexpected_trailing_tokens(self):
        with self.assertRaisesRegex(ParseError, "Expected end of line"):
            parse("show 1 show 2")

    def test_reports_excessive_expression_nesting_as_parse_error(self):
        source = "show " + "(" * 1100 + "1" + ")" * 1100
        with self.assertRaisesRegex(ParseError, "nesting exceeds the supported depth"):
            parse(source)
