import unittest

from star_language.errors import LexerError
from star_language.lexer import tokenize


class LexerTests(unittest.TestCase):
    def test_recognizes_values_operators_identifiers_and_newlines(self):
        tokens = tokenize('remember score_1 as 10.5 + "hi\\n" # note\n')
        self.assertEqual(
            [(token.kind, token.value) for token in tokens],
            [
                ("IDENT", "remember"), ("IDENT", "score_1"), ("IDENT", "as"),
                ("NUMBER", 10.5), ("+", "+"), ("STRING", "hi\n"),
                ("NEWLINE", "\n"), ("EOF", None),
            ],
        )

    def test_reports_invalid_character_location(self):
        with self.assertRaisesRegex(LexerError, "line 2, column 1"):
            tokenize("show 1\n$")

    def test_reports_unterminated_string(self):
        with self.assertRaisesRegex(LexerError, "Unterminated string"):
            tokenize('show "unfinished')

    def test_numeric_literals_outside_python_supported_range_are_star_errors(self):
        with self.assertRaisesRegex(LexerError, "Numeric literal exceeds") as integer_error:
            tokenize("show " + "9" * 5000)
        self.assertEqual((integer_error.exception.line, integer_error.exception.column), (1, 6))

        with self.assertRaisesRegex(LexerError, "Floating-point literal exceeds"):
            tokenize("show " + "9" * 400 + "." + "9" * 400)

    def test_non_decimal_digit_is_not_misread_as_numeric_literal(self):
        with self.assertRaisesRegex(LexerError, "Unexpected character"):
            tokenize("show ²")

    def test_utf8_byte_order_mark_is_ignored_at_source_start(self):
        tokens = tokenize("\ufeffshow 1")
        self.assertEqual([(token.kind, token.value) for token in tokens[:2]], [("IDENT", "show"), ("NUMBER", 1)])
