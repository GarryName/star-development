import math

from .errors import LexerError
from .tokens import Token


class Lexer:
    def __init__(self, source: str):
        self.source = source.removeprefix("\ufeff")
        self.index = 0
        self.line = 1
        self.column = 1

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []
        while self.index < len(self.source):
            char = self.source[self.index]
            if char in " \t\r":
                self._advance()
            elif char == "\n":
                tokens.append(Token("NEWLINE", "\n", self.line, self.column))
                self._advance()
            elif char == "#":
                while self.index < len(self.source) and self.source[self.index] != "\n":
                    self._advance()
            elif char == ";":
                while self.index < len(self.source) and self.source[self.index] != "\n":
                    self._advance()
            elif char in "\"'":
                tokens.append(self._string())
            elif char.isdecimal():
                tokens.append(self._number())
            elif char.isalpha() or char == "_":
                tokens.append(self._identifier())
            elif char in "+-*/%(),[]{}:.=":
                tokens.append(Token(char, char, self.line, self.column))
                self._advance()
            else:
                raise LexerError(f"Unexpected character {char!r}", self.line, self.column)

        tokens.append(Token("EOF", None, self.line, self.column))
        return tokens

    def _advance(self) -> str:
        char = self.source[self.index]
        self.index += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def _string(self) -> Token:
        quote = self._advance()
        line, column = self.line, self.column - 1
        value: list[str] = []
        escapes = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"', "'": "'"}
        while self.index < len(self.source):
            char = self._advance()
            if char == quote:
                return Token("STRING", "".join(value), line, column)
            if char == "\n":
                raise LexerError("Unterminated string literal", line, column)
            if char == "\\":
                if self.index >= len(self.source):
                    break
                escaped = self._advance()
                if escaped in escapes:
                    value.append(escapes[escaped])
                elif escaped == "u":
                    hex_digits = ""
                    for _ in range(4):
                        if self.index < len(self.source) and self.source[self.index] in "0123456789abcdefABCDEF":
                            hex_digits += self._advance()
                        else:
                            break
                    if len(hex_digits) == 4:
                        value.append(chr(int(hex_digits, 16)))
                    else:
                        raise LexerError(f"Invalid \\u escape: need 4 hex digits", self.line, self.column - 2)
                elif escaped == "U":
                    hex_digits = ""
                    for _ in range(8):
                        if self.index < len(self.source) and self.source[self.index] in "0123456789abcdefABCDEF":
                            hex_digits += self._advance()
                        else:
                            break
                    if len(hex_digits) == 8:
                        value.append(chr(int(hex_digits, 16)))
                    else:
                        raise LexerError(f"Invalid \\U escape: need 8 hex digits", self.line, self.column - 2)
                else:
                    raise LexerError(f"Unsupported escape sequence \\{escaped}", self.line, self.column - 2)
            else:
                value.append(char)
        raise LexerError("Unterminated string literal", line, column)

    def _number(self) -> Token:
        line, column = self.line, self.column
        start = self.index
        while self.index < len(self.source) and self.source[self.index].isdecimal():
            self._advance()
        is_float = False
        if (
            self.index + 1 < len(self.source)
            and self.source[self.index] == "."
            and self.source[self.index + 1].isdecimal()
        ):
            is_float = True
            self._advance()
            while self.index < len(self.source) and self.source[self.index].isdecimal():
                self._advance()
        # Scientific notation: e.g., 1.5e10, 2E5, 1e-5
        if self.index < len(self.source) and self.source[self.index] in ("e", "E"):
            is_float = True
            self._advance()
            if self.index < len(self.source) and self.source[self.index] in ("+", "-"):
                self._advance()
            exp_start = self.index
            while self.index < len(self.source) and self.source[self.index].isdecimal():
                self._advance()
            if self.index == exp_start:
                raise LexerError("Expected exponent digits after 'e'", line, column)
        text = self.source[start:self.index]
        try:
            value = float(text) if is_float else int(text)
        except (ValueError, OverflowError):
            raise LexerError("Numeric literal exceeds the supported range", line, column)
        if type(value) is float and not math.isfinite(value):
            raise LexerError("Floating-point literal exceeds the supported range", line, column)
        return Token("NUMBER", value, line, column)

    def _identifier(self) -> Token:
        line, column = self.line, self.column
        start = self.index
        while self.index < len(self.source):
            char = self.source[self.index]
            if not (char.isalnum() or char == "_"):
                break
            self._advance()
        return Token("IDENT", self.source[start:self.index], line, column)


def tokenize(source: str) -> list[Token]:
    return Lexer(source).tokenize()
