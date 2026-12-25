"""STAR Language source code formatter.

Formats STAR (.st) source into a canonical style:
  - Four-space indentation for blocks
  - Keywords in canonical lowercase
  - Consistent spacing around operators and delimiters
  - String interpolation uses $name for variables and ${expr} for expressions
  - Trailing newline at end of file
"""

from . import ast_nodes as ast
from .errors import ParseError
from .parser import parse


def _quote(value: str) -> str:
    """Quote a string value using double quotes with STAR escapes."""
    escaped = (
        value.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "\\r")
        .replace("\t", "\\t")
    )
    return '"' + escaped + '"'


def _needs_quotes(key: str) -> bool:
    """Return True if a dictionary key must be quoted."""
    if not key.isidentifier():
        return True
    reserved = {
        "remember", "set", "change", "show", "if", "otherwise", "end", "repeat",
        "times", "while", "until", "create", "action", "do", "return", "as", "to",
        "by", "yes", "no", "nothing", "and", "or", "not", "is", "greater", "less",
        "equal", "stop", "continue", "repeating", "try", "handle", "error",
    }
    return key.casefold() in reserved


def format_expression(expression: ast.Expr) -> str:
    """Format a single expression to canonical STAR source."""
    return _format_expression(expression, 0)

def _format_expression(expression: ast.Expr, parent_precedence: int = 0) -> str:
    if isinstance(expression, ast.Literal):
        if expression.value is None:
            return "nothing"
        if expression.value is True:
            return "yes"
        if expression.value is False:
            return "no"
        if isinstance(expression.value, str):
            return _quote(expression.value)
        return repr(expression.value)

    if isinstance(expression, ast.Variable):
        return expression.name

    if isinstance(expression, ast.Template):
        pieces: list[str] = []
        for index, part in enumerate(expression.parts):
            if isinstance(part, str):
                pieces.append(part)
            else:
                next_part = index + 1
                while (
                    next_part < len(expression.parts)
                    and isinstance(expression.parts[next_part], ast.Variable)
                ):
                    next_part += 1
                suffix = expression.parts[next_part] if next_part < len(expression.parts) else ""
                if (
                    isinstance(part, ast.Variable)
                    and isinstance(suffix, str)
                    and suffix
                    and (suffix[0].isalnum() or suffix[0] == "_")
                ):
                    pieces.append("${" + part.name + "}")
                elif isinstance(part, ast.Variable):
                    pieces.append("$" + part.name)
                else:
                    pieces.append("${" + _format_expression(part) + "}")
        return _quote("".join(pieces))

    if isinstance(expression, ast.Unary):
        separator = " " if expression.operator == "not" else ""
        result = f"{expression.operator}{separator}{_format_expression(expression.operand, 6)}"
        return f"({result})" if 6 < parent_precedence else result

    if isinstance(expression, ast.Binary):
        precedence = {
            "or": 1,
            "and": 2,
            "is equal to": 3,
            "is not equal to": 3,
            "is greater than": 3,
            "is less than": 3,
            "is greater than or equal to": 3,
            "is less than or equal to": 3,
            "+": 4,
            "-": 4,
            "*": 5,
            "/": 5,
            "%": 5,
        }[expression.operator]
        operator = expression.operator.upper() if expression.operator in {"and", "or"} else expression.operator
        result = (
            f"{_format_expression(expression.left, precedence)} {operator} "
            f"{_format_expression(expression.right, precedence + 1)}"
        )
        return f"({result})" if precedence < parent_precedence else result

    if isinstance(expression, ast.Call):
        prefix = f"{_format_expression(expression.namespace, 7)}." if expression.namespace is not None else ""
        arguments = ", ".join(_format_expression(argument) for argument in expression.arguments)
        return f"{prefix}{expression.name}({arguments})"

    if isinstance(expression, ast.ListLiteral):
        if not expression.elements:
            return "[]"
        return "[" + ", ".join(_format_expression(item) for item in expression.elements) + "]"

    if isinstance(expression, ast.DictionaryLiteral):
        if not expression.entries:
            return "{}"
        pairs = []
        for key, value in expression.entries:
            formatted_key = _quote(key) if _needs_quotes(key) else key
            pairs.append(f"{formatted_key}: {_format_expression(value)}")
        return "{" + ", ".join(pairs) + "}"

    if isinstance(expression, ast.Index):
        return f"{_format_expression(expression.collection, 7)}[{_format_expression(expression.key)}]"

    if isinstance(expression, ast.Property):
        return f"{_format_expression(expression.collection, 7)}.{expression.name}"

    raise TypeError(f"Unknown expression node: {type(expression).__name__}")


def format_program(source: str) -> str:
    """Format a complete STAR program source string."""
    statements = parse(source)
    output: list[str] = []
    _format_block(statements, output, 0)
    return "\n".join(output) + ("\n" if output else "")


def _format_block(statements: list[ast.Statement], output: list[str], indent: int) -> None:
    prefix = "    " * indent
    for statement in statements:
        line: str | None = None

        if isinstance(statement, ast.Remember):
            line = f"remember {statement.name} as {format_expression(statement.value)}"
        elif isinstance(statement, ast.SetVariable):
            line = f"set {statement.name} to {format_expression(statement.value)}"
        elif isinstance(statement, ast.Change):
            line = f"change {statement.name} by {format_expression(statement.value)}"
        elif isinstance(statement, ast.ChangeByTarget):
            line = f"change {format_expression(statement.target)} by {format_expression(statement.amount)}"
        elif isinstance(statement, ast.AssignTarget):
            line = f"change {format_expression(statement.target)} to {format_expression(statement.value)}"
        elif isinstance(statement, ast.AddTo):
            line = f"add {format_expression(statement.value)} to {format_expression(statement.collection)}"
        elif isinstance(statement, ast.RemoveFrom):
            line = f"remove {format_expression(statement.value)} from {format_expression(statement.collection)}"
        elif isinstance(statement, ast.Import):
            if statement.path.startswith("std:"):
                line = f"use {statement.path[4:]} as {statement.alias}"
            elif statement.path.startswith("host:"):
                line = f"use host {statement.path[5:]} as {statement.alias}"
            else:
                line = f"use {_quote(statement.path)} as {statement.alias}"
        elif isinstance(statement, ast.Show):
            line = f"show {format_expression(statement.value)}"
        elif isinstance(statement, ast.Do):
            line = f"do {format_expression(statement.call)}"
        elif isinstance(statement, ast.Return):
            if isinstance(statement.value, ast.Literal) and statement.value.value is None:
                line = "return"
            else:
                line = f"return {format_expression(statement.value)}"
        elif isinstance(statement, ast.LoopControl):
            line = f"{statement.action} repeating"

        if line is not None:
            output.append(prefix + line)
            continue

        if isinstance(statement, ast.FunctionDef):
            defaults = statement.defaults or [None] * len(statement.parameters)
            parameters = []
            for name, default in zip(statement.parameters, defaults):
                if default is None:
                    parameters.append(name)
                else:
                    parameters.append(f"{name} as {format_expression(default)}")
            output.append(f"{prefix}create action {statement.name}({', '.join(parameters)})")
            _format_block(statement.body, output, indent + 1)
            output.append(f"{prefix}end")
            continue

        if isinstance(statement, ast.If):
            output.append(f"{prefix}if {format_expression(statement.condition)}")
            _format_block(statement.then_body, output, indent + 1)
            if statement.otherwise_body:
                output.append(f"{prefix}otherwise")
                _format_block(statement.otherwise_body, output, indent + 1)
            output.append(f"{prefix}end")
            continue

        if isinstance(statement, ast.Repeat):
            if statement.mode == "for_each":
                header = f"repeat for each {statement.iterator} in {format_expression(statement.value)}"
            elif statement.mode in {"while", "until"}:
                header = f"repeat {statement.mode} {format_expression(statement.value)}"
            else:
                header = f"repeat ({format_expression(statement.value)}) times"
            output.append(prefix + header)
            _format_block(statement.body, output, indent + 1)
            output.append(prefix + "end")
            continue

        if isinstance(statement, ast.TryCatch):
            output.append(prefix + "try")
            _format_block(statement.try_body, output, indent + 1)
            output.append(f"{prefix}handle error as {statement.error_name}")
            _format_block(statement.handler_body, output, indent + 1)
            output.append(prefix + "end")
            continue

        raise TypeError(f"Unknown statement node: {type(statement).__name__}")
