from . import ast_nodes as ast
from .errors import ParseError
from .tokens import Token


COMPARISONS = (
    ("is", "greater", "than", "or", "equal", "to"),
    ("is", "less", "than", "or", "equal", "to"),
    ("is", "not", "equal", "to"),
    ("is", "greater", "than"),
    ("is", "less", "than"),
    ("is", "equal", "to"),
)
PRECEDENCE = {"or": 1, "and": 2, "comparison": 3, "+": 4, "-": 4, "*": 5, "/": 5, "%": 5, "div": 5}
RESERVED_WORDS = {
    "remember", "set", "change", "show", "if", "otherwise", "end", "repeat",
    "times", "while", "until", "create", "action", "do", "return", "as", "to",
    "by", "yes", "no", "nothing", "and", "or", "not", "is", "greater", "less", "equal",
    "stop", "break", "continue", "repeating",
    "try", "handle", "error",
    "div",
}


def _identifier_start(char: str) -> bool:
    return char == "_" or char.isalpha()


def _identifier_continue(char: str) -> bool:
    return char == "_" or char.isalnum()


def _has_interpolation(text: str) -> bool:
    for index, char in enumerate(text[:-1]):
        if char == "$" and (
            text[index + 1] == "{" or _identifier_start(text[index + 1])
        ):
            return True
    return False


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.index = 0
        self._open_blocks: list[tuple[str, Token]] = []

    def parse(self) -> list[ast.Statement]:
        statements: list[ast.Statement] = []
        self._skip_newlines()
        while not self._check("EOF"):
            statements.append(self._statement())
            self._end_line()
            self._skip_newlines()
        return statements

    def _statement(self) -> ast.Statement:
        start = self._expect_word()
        word = start.value.casefold()
        if word == "remember":
            name = self._expect_identifier("Expected a variable name")
            self._expect_word("as")
            return ast.Remember(start.line, start.column, name.value, self._expression())
        if word == "set":
            name = self._expect_identifier("Expected a variable name")
            target = ast.Variable(name.line, name.column, name.value)
            if self._match_word("to"):
                return ast.SetVariable(start.line, start.column, name.value, self._expression())
            target = self._finish_postfix(target)
            self._expect_word("to")
            return ast.AssignTarget(start.line, start.column, target, self._expression())
        if word == "change":
            name = self._expect_identifier("Expected a variable name")
            target = ast.Variable(name.line, name.column, name.value)
            if self._match_word("by"):
                return ast.Change(start.line, start.column, name.value, self._expression())
            if self._match_word("to"):
                return ast.AssignTarget(start.line, start.column, target, self._expression())
            target = self._finish_postfix(target)
            if self._match_word("by"):
                return ast.ChangeByTarget(start.line, start.column, target, self._expression())
            self._expect_word("to")
            return ast.AssignTarget(start.line, start.column, target, self._expression())
        if word == "add":
            value = self._expression()
            self._expect_word("to")
            return ast.AddTo(start.line, start.column, value, self._expression())
        if word == "remove":
            value = self._expression()
            self._expect_word("from")
            return ast.RemoveFrom(start.line, start.column, value, self._expression())
        if word == "use":
            if self._match_word("host"):
                name = self._expect_identifier("Expected a host module name")
                self._expect_word("as")
                alias = self._expect_identifier("Expected a module alias")
                return ast.Import(start.line, start.column, f"host:{name.value}", str(alias.value))
            path = self._peek()
            if path.kind not in ("STRING", "IDENT"):
                raise ParseError("Expected a quoted file path or standard library module name", path.line, path.column)
            self._advance()
            alias = None
            if self._match_word("as"):
                alias_token = self._expect_identifier("Expected a module alias")
                alias = str(alias_token.value)
            else:
                # Derive alias from module path
                module_path = str(path.value)
                if path.kind == "IDENT":
                    module_path = f"std:{module_path.casefold()}"
                    alias = module_path
                else:
                    alias = Path(str(path.value)).stem
            module_path = str(path.value)
            if path.kind == "IDENT":
                module_path = f"std:{module_path.casefold()}"
            return ast.Import(start.line, start.column, module_path, alias)
        if word == "show":
            return ast.Show(start.line, start.column, self._expression())
        if word == "if":
            condition = self._expression()
            self._end_line()
            self._open_blocks.append(("if", start))
            then_body, stop = self._block({"otherwise", "end"})
            otherwise_body: list[ast.Statement] = []
            if stop == "otherwise":
                self._expect_word("otherwise")
                self._end_line()
                otherwise_body, stop = self._block({"end"})
            self._expect_word("end")
            self._open_blocks.pop()
            return ast.If(start.line, start.column, condition, then_body, otherwise_body)
        if word == "try":
            self._open_blocks.append(("try", start))
            self._end_line()
            try_body, _ = self._block({"handle", "catch"})
            if self._match_word("handle"):
                self._expect_word("error")
            elif self._match_word("catch"):
                pass  # `catch` is an alias for `handle error`
            else:
                token = self._peek()
                raise ParseError("Expected 'handle error' or 'catch' after try block", token.line, token.column)
            error_name = "error"
            if self._match_word("as"):
                error_name = str(self._expect_identifier("Expected an error variable name").value)
            elif self._peek().kind == "IDENT":
                error_name = str(self._advance().value)
            self._end_line()
            handler_body, _ = self._block({"end"})
            self._expect_word("end")
            self._open_blocks.pop()
            return ast.TryCatch(start.line, start.column, try_body, error_name, handler_body)
        if word == "repeat":
            iterator = None
            if self._match_word("for"):
                next_token = self._peek()
                next_word = str(next_token.value).casefold()
                if next_word == "each":
                    self._advance()
                    iterator_token = self._expect_identifier("Expected an iteration variable name")
                    iterator = str(iterator_token.value)
                    self._expect_word("in")
                    mode, value = "for_each", self._expression()
                else:
                    iterator_token = self._expect_identifier("Expected an iteration variable name")
                    iterator = str(iterator_token.value)
                    self._expect_word("from")
                    start_expr = self._expression()
                    self._expect_word("to")
                    end_expr = self._expression()
                    mode, value = "for_range", [start_expr, end_expr]
            elif self._match_word("while"):
                mode, value = "while", self._expression()
            elif self._match_word("until"):
                mode, value = "until", self._expression()
            else:
                parenthesized = self._match("(")
                value = self._expression()
                if parenthesized:
                    self._expect(")", "Expected ')' after repetition count")
                self._expect_word("times")
                mode = "times"
            self._end_line()
            self._open_blocks.append(("repeat", start))
            body, _ = self._block({"end"})
            self._expect_word("end")
            self._open_blocks.pop()
            return ast.Repeat(start.line, start.column, mode, value, body, iterator)
        if word == "create":
            self._expect_word("action")
            name = self._expect_identifier("Expected an action name")
            parameters: list[str] = []
            defaults: list[ast.Expr | None] = []
            if self._match("("):
                if not self._check(")"):
                    parameters.append(str(self._expect_identifier("Expected a parameter name").value))
                    defaults.append(self._parameter_default())
                    while self._match(","):
                        had_optional = any(default is not None for default in defaults)
                        parameters.append(str(self._expect_identifier("Expected a parameter name").value))
                        default = self._parameter_default()
                        if had_optional and default is None:
                            token = self._peek()
                            raise ParseError("Required parameters must precede optional parameters", token.line, token.column)
                        defaults.append(default)
                self._expect(")", "Expected ')' after parameters")
            if len(set(parameters)) != len(parameters):
                raise ParseError("Duplicate parameter name", name.line, name.column)
            self._end_line()
            self._open_blocks.append(("action", start))
            body, _ = self._block({"end"})
            self._expect_word("end")
            self._open_blocks.pop()
            return ast.FunctionDef(start.line, start.column, name.value, parameters, body, defaults)
        if word == "do":
            expression = self._expression()
            if isinstance(expression, ast.Call):
                call = expression
            elif isinstance(expression, ast.Variable):
                call = ast.Call(expression.line, expression.column, expression.name, [])
            elif isinstance(expression, ast.Property):
                call = ast.Call(expression.line, expression.column, expression.name, [], expression.collection)
            else:
                raise ParseError("Expected an action call after 'do'", expression.line, expression.column)
            return ast.Do(start.line, start.column, call)
        if word == "return":
            value = ast.Literal(start.line, start.column, None) if self._check("NEWLINE") or self._check("EOF") else self._expression()
            return ast.Return(start.line, start.column, value)
        if word in ("stop", "break", "continue"):
            if self._match_word("repeating"):
                pass  # explicit `stop repeating` / `break repeating` / `continue repeating`
            return ast.LoopControl(start.line, start.column, word)
        raise ParseError(f"Unknown statement {start.value!r}", start.line, start.column)

    def _block(self, stop_words: set[str]) -> tuple[list[ast.Statement], str]:
        body: list[ast.Statement] = []
        self._skip_newlines()
        while not self._check("EOF"):
            if self._is_word_in(stop_words):
                return body, str(self._peek().value).casefold()
            body.append(self._statement())
            self._end_line()
            self._skip_newlines()
        if self._open_blocks:
            construct_name, start_token = self._open_blocks[-1]
            raise ParseError(
                f"Missing 'end' for {construct_name} started at line {start_token.line}, column {start_token.column}",
                start_token.line,
                start_token.column,
            )
        raise ParseError("Expected 'end' before end of file", self._peek().line, self._peek().column)

    def _expression(self, minimum: int = 0, allow_postfix: bool = True) -> ast.Expr:
        token = self._advance()
        if token.kind == "NUMBER" or token.kind == "STRING":
            has_template = token.kind == "STRING" and _has_interpolation(str(token.value))
            left = self._template(token) if has_template else ast.Literal(token.line, token.column, token.value)
        elif token.kind == "IDENT":
            word = str(token.value).casefold()
            if word == "yes":
                left = ast.Literal(token.line, token.column, True)
            elif word == "no":
                left = ast.Literal(token.line, token.column, False)
            elif word == "nothing":
                left = ast.Literal(token.line, token.column, None)
            elif word == "not":
                left = ast.Unary(token.line, token.column, "not", self._expression(6))
            elif self._match("("):
                left = ast.Call(token.line, token.column, str(token.value), self._arguments_after_open())
            else:
                left = ast.Variable(token.line, token.column, str(token.value))
        elif token.kind == "[":
            left = self._list_literal(token)
        elif token.kind == "{":
            left = self._dictionary_literal(token)
        elif token.kind in ("+", "-"):
            left = ast.Unary(token.line, token.column, token.kind, self._expression(6))
        elif token.kind == "(":
            left = self._expression()
            self._expect(")", "Expected ')' after expression")
        else:
            raise ParseError("Expected an expression", token.line, token.column)

        while True:
            if allow_postfix:
                postfix = self._finish_one_postfix(left)
                if postfix is not None:
                    left = postfix
                    continue
            operator, length = self._infix_operator()
            precedence = PRECEDENCE.get(operator, 3 if operator.startswith("is ") else 0)
            if not operator or precedence < minimum:
                break
            op_token = self._peek()
            self.index += length
            right = self._expression(precedence + 1)
            left = ast.Binary(op_token.line, op_token.column, left, operator, right)
        return left

    def _list_literal(self, opening: Token) -> ast.ListLiteral:
        elements: list[ast.Expr] = []
        self._skip_newlines()
        if not self._check("]"):
            elements.append(self._expression())
            while True:
                self._skip_newlines()
                if not self._match(","):
                    break
                self._skip_newlines()
                if self._check("]"):
                    break
                elements.append(self._expression())
        self._expect("]", "Expected ']' after list items")
        return ast.ListLiteral(opening.line, opening.column, elements)

    def _parameter_default(self) -> ast.Expr | None:
        if not self._match_word("as"):
            return None
        return self._expression()

    def _template(self, token: Token) -> ast.Template:
        text = str(token.value)
        parts: list[str | ast.Expr] = []
        cursor = 0
        text_start = 0
        while cursor < len(text):
            if text.startswith("${", cursor):
                parts.append(text[text_start:cursor])
                end = _interpolation_end(text, cursor + 2)
                if end < 0:
                    raise ParseError("Unterminated string interpolation", token.line, token.column)
                content = text[cursor + 2:end].strip()
                if not content:
                    raise ParseError("String interpolation cannot be empty", token.line, token.column)
                parts.append(parse_expression(content, token.line, token.column + cursor + 2))
                cursor = end + 1
                text_start = cursor
            elif (
                text[cursor] == "$"
                and cursor + 1 < len(text)
                and _identifier_start(text[cursor + 1])
            ):
                parts.append(text[text_start:cursor])
                end = cursor + 2
                while end < len(text) and _identifier_continue(text[end]):
                    end += 1
                name = text[cursor + 1:end]
                parts.append(parse_expression(name, token.line, token.column + cursor + 1))
                cursor = end
                text_start = cursor
            else:
                cursor += 1
        parts.append(text[text_start:])
        if not parts:
            parts.append(text)
        return ast.Template(token.line, token.column, parts)

    def _dictionary_literal(self, opening: Token) -> ast.DictionaryLiteral:
        entries: list[tuple[str | int | float, ast.Expr]] = []
        keys: set = set()
        self._skip_newlines()
        while not self._check("}"):
            key = self._peek()
            if key.kind not in ("IDENT", "STRING"):
                raise ParseError("Dictionary keys must be strings", key.line, key.column)
            self._advance()
            key_name = str(key.value)
            if key_name in keys:
                raise ParseError(f"Duplicate dictionary key {key_name!r}", key.line, key.column)
            keys.add(key_name)
            self._expect(":", "Expected ':' after dictionary key")
            self._skip_newlines()
            entries.append((key_name, self._expression()))
            if self._match(","):
                self._skip_newlines()
                continue
            if self._check("}"):
                break
            if self._check("NEWLINE"):
                self._skip_newlines()
                if self._match(","):
                    self._skip_newlines()
                if self._check("}"):
                    break
                continue
            token = self._peek()
            raise ParseError("Expected ',' or a new line between dictionary entries", token.line, token.column)
        self._expect("}", "Expected '}' after dictionary entries")
        return ast.DictionaryLiteral(opening.line, opening.column, entries)

    def _finish_postfix(self, expression: ast.Expr) -> ast.Expr:
        while True:
            result = self._finish_one_postfix(expression)
            if result is None:
                return expression
            expression = result

    def _finish_one_postfix(self, expression: ast.Expr) -> ast.Expr | None:
        token = self._peek()
        if self._match("."):
            name = self._peek()
            if name.kind != "IDENT":
                raise ParseError("Expected a property name after '.'", name.line, name.column)
            self._advance()
            return ast.Property(token.line, token.column, expression, str(name.value))
        if self._match("["):
            key = self._expression()
            self._expect("]", "Expected ']' after index")
            return ast.Index(token.line, token.column, expression, key)
        if self._match_word("at"):
            key = self._expression(6, allow_postfix=False)
            return ast.Index(token.line, token.column, expression, key)
        if self._match("("):
            if not isinstance(expression, ast.Property):
                raise ParseError("Only named actions and module actions can be called", token.line, token.column)
            arguments = self._arguments_after_open()
            return ast.Call(token.line, token.column, expression.name, arguments, expression.collection)
        return None

    def _infix_operator(self) -> tuple[str, int]:
        token = self._peek()
        if token.kind in ("+", "-", "*", "/", "%"):
            return str(token.value), 1
        if token.kind != "IDENT":
            return "", 0
        word = str(token.value).casefold()
        if word in ("and", "or"):
            return word, 1
        if word == "div":
            return "div", 1
        if word == "is":
            words = [str(t.value).casefold() for t in self.tokens[self.index:self.index + 6] if t.kind == "IDENT"]
            for phrase in COMPARISONS:
                if tuple(words[:len(phrase)]) == phrase:
                    return " ".join(phrase), len(phrase)
        return "", 0

    def _arguments(self) -> list[ast.Expr]:
        return self._arguments_after_open()

    def _arguments_after_open(self) -> list[ast.Expr]:
        arguments: list[ast.Expr] = []
        if not self._check(")"):
            arguments.append(self._expression())
            while self._match(","):
                arguments.append(self._expression())
        self._expect(")", "Expected ')' after arguments")
        return arguments

    def _expect_identifier(self, message: str) -> Token:
        token = self._peek()
        if token.kind != "IDENT" or str(token.value).casefold() in RESERVED_WORDS:
            raise ParseError(message, token.line, token.column)
        return self._advance()

    def _expect_word(self, expected: str | None = None) -> Token:
        token = self._peek()
        if token.kind != "IDENT" or (expected and str(token.value).casefold() != expected):
            message = f"Expected '{expected}'" if expected else "Expected a statement"
            raise ParseError(message, token.line, token.column)
        return self._advance()

    def _match_word(self, word: str) -> bool:
        if self._peek().kind == "IDENT" and str(self._peek().value).casefold() == word:
            self.index += 1
            return True
        return False

    def _is_word_in(self, words: set[str]) -> bool:
        return self._peek().kind == "IDENT" and str(self._peek().value).casefold() in words

    def _expect(self, kind: str, message: str) -> Token:
        if not self._check(kind):
            token = self._peek()
            raise ParseError(message, token.line, token.column)
        return self._advance()

    def _match(self, kind: str) -> bool:
        if self._check(kind):
            self.index += 1
            return True
        return False

    def _check(self, kind: str) -> bool:
        return self._peek().kind == kind

    def _peek(self) -> Token:
        return self.tokens[self.index]

    def _advance(self) -> Token:
        token = self._peek()
        if token.kind != "EOF":
            self.index += 1
        return token

    def _end_line(self) -> None:
        if not self._check("NEWLINE") and not self._check("EOF"):
            token = self._peek()
            raise ParseError("Expected end of line", token.line, token.column)
        self._skip_newlines()

    def _skip_newlines(self) -> None:
        while self._match("NEWLINE"):
            pass


def parse(source: str) -> list[ast.Statement]:
    from .lexer import tokenize
    tokens = tokenize(source)
    try:
        return Parser(tokens).parse()
    except RecursionError:
        end = tokens[-1]
        raise ParseError("Program nesting exceeds the supported depth", end.line, end.column)


def parse_expression(source: str, line: int = 1, column: int = 1) -> ast.Expr:
    from .lexer import tokenize
    tokens = tokenize(source)
    if tokens and tokens[0].kind != "EOF":
        from dataclasses import replace
        tokens = [replace(token, line=token.line + line - 1, column=token.column + column - 1 if token.line == 1 else token.column) for token in tokens]
    parser = Parser(tokens)
    try:
        expression = parser._expression()
        if not parser._check("EOF"):
            token = parser._peek()
            raise ParseError("Unexpected content in string interpolation", token.line, token.column)
        return expression
    except RecursionError:
        end = tokens[-1]
        raise ParseError("Expression nesting exceeds the supported depth", end.line, end.column)


def _interpolation_end(text: str, start: int) -> int:
    nesting = 0
    quote = ""
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = ""
            continue
        if char in "\"'":
            quote = char
        elif char in "([{":
            nesting += 1
        elif char in ")]":
            nesting -= 1
        elif char == "}":
            if nesting == 0:
                return index
            nesting -= 1
    return -1
