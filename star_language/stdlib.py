import json
import math
import random
import time
from pathlib import Path
from typing import Callable

from .errors import RuntimeStarError
from .runtime import Environment, ModuleNamespace, NativeFunction

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_WAIT_SECONDS = 60.0
BLOCKED_PATH_NAMES = {
    ".git", ".hg", ".svn", ".env", ".env.local", ".env.development",
    ".env.production", "credentials.json", "secrets.json", "id_rsa",
    "id_ed25519",
}
BLOCKED_PATH_SUFFIXES = {".pem", ".key", ".p12", ".pfx"}


def _is_blocked_path_name(name: str) -> bool:
    lowered = name.casefold()
    return lowered in BLOCKED_PATH_NAMES or lowered.startswith(".env.")


def _arity(name: str, minimum: int, maximum: int | None = None) -> Callable:
    def check(arguments: list[object], line: int, column: int, interpreter) -> object:
        upper = maximum if maximum is not None else "unlimited"
        if len(arguments) < minimum or (maximum is not None and len(arguments) > maximum):
            raise RuntimeStarError(f"{name} expects {minimum} to {upper} argument(s)", line, column)
        return arguments
    return check


def _number(value: object, name: str, line: int, column: int) -> int | float:
    if type(value) not in (int, float):
        raise RuntimeStarError(f"{name} expects a number", line, column)
    if type(value) is float and not math.isfinite(value):
        raise RuntimeStarError(f"{name} expects a finite number", line, column)
    return value


def _string(value: object, name: str, line: int, column: int) -> str:
    if type(value) is not str:
        raise RuntimeStarError(f"{name} expects a string", line, column)
    return value


def _list(value: object, name: str, line: int, column: int) -> list:
    if type(value) is not list:
        raise RuntimeStarError(f"{name} expects a list", line, column)
    return value


def _deep_equal(left: object, right: object, seen: set[tuple[int, int]] | None = None) -> bool:
    if type(left) is not type(right):
        return False
    if type(left) not in (list, dict):
        return left == right
    if seen is None:
        seen = set()
    pair = (id(left), id(right))
    if pair in seen:
        return True
    seen.add(pair)
    if type(left) is list:
        return len(left) == len(right) and all(
            _deep_equal(a, b, seen) for a, b in zip(left, right)
        )
    return left.keys() == right.keys() and all(
        _deep_equal(left[key], right[key], seen) for key in left
    )


def _make_function(
    name: str,
    minimum: int,
    maximum: int | None,
    implementation: Callable,
) -> NativeFunction:
    def invoke(arguments: list[object], line: int, column: int, interpreter) -> object:
        _arity(name, minimum, maximum)(arguments, line, column, interpreter)
        try:
            return implementation(arguments, line, column, interpreter)
        except RuntimeStarError:
            raise
        except (ValueError, OverflowError) as exc:
            raise RuntimeStarError(f"{name} could not process the supplied value: {exc}", line, column)
    return NativeFunction(name, invoke)


def _math_functions() -> dict[str, NativeFunction]:
    def unary_math(name: str, operation: Callable) -> NativeFunction:
        return _make_function(name, 1, 1, lambda args, line, col, _: operation(_number(args[0], name, line, col)))

    def round_value(args, line, col, _):
        value = _number(args[0], "round", line, col)
        digits = args[1] if len(args) == 2 else 0
        if type(digits) is not int:
            raise RuntimeStarError("round expects an integer number of decimal places", line, col)
        return round(value, digits)

    def min_max(name: str, operation: Callable) -> NativeFunction:
        def apply(args, line, col, _):
            for value in args:
                _number(value, name, line, col)
            return operation(args)
        return _make_function(name, 1, None, apply)

    return {
        "abs": unary_math("abs", abs),
        "round": _make_function("round", 1, 2, round_value),
        "floor": unary_math("floor", math.floor),
        "ceiling": unary_math("ceiling", math.ceil),
        "square": unary_math("square", lambda value: value * value),
        "sqrt": unary_math("sqrt", math.sqrt),
        "pi": _make_function("pi", 0, 0, lambda *_: math.pi),
        "e": _make_function("e", 0, 0, lambda *_: math.e),
        "tan": unary_math("tan", math.tan),
        "pow": _make_function("pow", 2, 2, lambda args, line, col, _: math.pow(_number(args[0], "pow", line, col), _number(args[1], "pow", line, col))),
        "sign": unary_math("sign", lambda x: 1 if x > 0 else (-1 if x < 0 else 0)),
        "min": min_max("min", min),
        "max": min_max("max", max),
    }


def _random_functions() -> dict[str, NativeFunction]:
    def integer(args, line, col, _):
        low = args[0]
        high = args[1]
        if type(low) is not int or type(high) is not int:
            raise RuntimeStarError("random.integer expects integer bounds", line, col)
        if low > high:
            raise RuntimeStarError("random.integer lower bound must not exceed upper bound", line, col)
        return random.randint(low, high)

    def choice(args, line, col, _):
        values = _list(args[0], "random.choice", line, col)
        if not values:
            raise RuntimeStarError("random.choice cannot choose from an empty list", line, col)
        return random.choice(values)

    def shuffle(args, line, col, _):
        result = list(_list(args[0], "random.shuffle", line, col))
        random.shuffle(result)
        return result

    return {
        "integer": _make_function("random.integer", 2, 2, integer),
        "decimal": _make_function("random.decimal", 0, 0, lambda *_: random.random()),
        "choice": _make_function("random.choice", 1, 1, choice),
        "shuffle": _make_function("random.shuffle", 1, 1, shuffle),
    }


def _text_functions() -> dict[str, NativeFunction]:
    def replace(args, line, col, _):
        value, old, new = (_string(args[i], "text.replace", line, col) for i in range(3))
        return value.replace(old, new)

    def join(args, line, col, _):
        separator = _string(args[0], "text.join", line, col)
        values = _list(args[1], "text.join", line, col)
        if any(type(value) is not str for value in values):
            raise RuntimeStarError("text.join list items must all be strings", line, col)
        return separator.join(values)

    def contains(args, line, col, _):
        container, item = args
        if type(container) is str and type(item) is str:
            return item in container
        if type(container) is list:
            return any(_deep_equal(value, item) for value in container)
        if type(container) is dict and type(item) is str:
            return item in container
        raise RuntimeStarError("text.contains expects a string/list/dictionary and compatible search value", line, col)

    def split(args, line, col, _):
        value, separator = (_string(args[i], "text.split", line, col) for i in range(2))
        if not separator:
            raise RuntimeStarError("text.split separator cannot be empty", line, col)
        return value.split(separator)

    def trim(args, line, col, _):
        value = _string(args[0], "text.trim", line, col)
        return value.strip()

    def at(args, line, col, _):
        value = _string(args[0], "text.at", line, col)
        index = args[1]
        if type(index) is not int:
            raise RuntimeStarError("text.at expects an integer index", line, col)
        if index < 0 or index >= len(value):
            raise RuntimeStarError("text.at index is out of range", line, col)
        return value[index]

    return {
        "length": _make_function("text.length", 1, 1, lambda args, line, col, _: len(args[0]) if type(args[0]) in (str, list, dict) else _bad_type("text.length", line, col)),
        "at": _make_function("text.at", 2, 2, at),
        "uppercase": _make_function("text.uppercase", 1, 1, lambda args, line, col, _: _string(args[0], "text.uppercase", line, col).upper()),
        "lowercase": _make_function("text.lowercase", 1, 1, lambda args, line, col, _: _string(args[0], "text.lowercase", line, col).lower()),
        "trim": _make_function("text.trim", 1, 1, trim),
        "contains": _make_function("text.contains", 2, 2, contains),
        "replace": _make_function("text.replace", 3, 3, replace),
        "split": _make_function("text.split", 2, 2, split),
        "join": _make_function("text.join", 2, 2, join),
    }


def _bad_type(name: str, line: int, column: int):
    raise RuntimeStarError(f"{name} expects a string, list, or dictionary", line, column)


def _json_functions() -> dict[str, NativeFunction]:
    def parse_json(args, line, col, _):
        def reject_constant(value: str):
            raise ValueError(f"Non-standard JSON number {value!r} is not supported")
        def parse_finite_float(value: str):
            result = float(value)
            if not math.isfinite(result):
                raise ValueError("Non-finite floating-point numbers are not supported")
            return result
        try:
            return json.loads(
                _string(args[0], "json.parse", line, col),
                parse_constant=reject_constant,
                parse_float=parse_finite_float,
            )
        except json.JSONDecodeError as exc:
            raise RuntimeStarError(f"Invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}", line, col)
        except ValueError as exc:
            raise RuntimeStarError(f"Invalid JSON: {exc}", line, col)

    def encode(args, line, col, _):
        try:
            return json.dumps(
                args[0],
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            )
        except (TypeError, ValueError, RecursionError) as exc:
            raise RuntimeStarError(f"Value cannot be encoded as JSON: {exc}", line, col)

    return {
        "parse": _make_function("json.parse", 1, 1, parse_json),
        "encode": _make_function("json.encode", 1, 1, encode),
    }


def _project_path(path_value: object, name: str, line: int, column: int, interpreter) -> Path:
    relative = _string(path_value, name, line, column)
    requested = Path(relative)
    if requested.is_absolute():
        raise RuntimeStarError(f"{name} requires a relative path", line, column)
    root = interpreter.project_root
    if root is None:
        raise RuntimeStarError(f"{name} requires a STAR project root", line, column)
    resolved = (root / requested).resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        raise RuntimeStarError(f"{name} path escapes the STAR project directory", line, column)
    if any(_is_blocked_path_name(part) for part in resolved.relative_to(root).parts):
        raise RuntimeStarError(f"{name} cannot access secret or metadata paths", line, column)
    if resolved.suffix.casefold() in BLOCKED_PATH_SUFFIXES:
        raise RuntimeStarError(f"{name} cannot access private key files", line, column)
    return resolved


def _file_functions() -> dict[str, NativeFunction]:
    def exists(args, line, col, interpreter):
        return _project_path(args[0], "files.exists", line, col, interpreter).exists()

    def read(args, line, col, interpreter):
        path = _project_path(args[0], "files.read", line, col, interpreter)
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                raise RuntimeStarError(f"files.read limit is {MAX_FILE_BYTES} bytes", line, col)
            return path.read_text(encoding="utf-8")
        except OSError as exc:
            raise RuntimeStarError(f"files.read failed: {exc}", line, col)
        except UnicodeError as exc:
            raise RuntimeStarError(f"files.read requires UTF-8 text: {exc}", line, col)

    def write(args, line, col, interpreter):
        path = _project_path(args[0], "files.write", line, col, interpreter)
        content = _string(args[1], "files.write", line, col)
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            raise RuntimeStarError(f"files.write limit is {MAX_FILE_BYTES} bytes", line, col)
        try:
            if not path.parent.exists():
                raise RuntimeStarError(f"files.write: parent directory does not exist: {path.parent}", line, col)
            path.write_text(content, encoding="utf-8")
        except OSError as exc:
            raise RuntimeStarError(f"files.write failed: {exc}", line, col)
        return None

    def create_folder(args, line, col, interpreter):
        path = _project_path(args[0], "files.create_folder", line, col, interpreter)
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise RuntimeStarError(f"files.create_folder failed: {exc}", line, col)
        return None

    def list_files(args, line, col, interpreter):
        path = _project_path(args[0], "files.list", line, col, interpreter)
        try:
            return sorted(
                item.name for item in path.iterdir()
                if not _is_blocked_path_name(item.name)
                and item.suffix.casefold() not in BLOCKED_PATH_SUFFIXES
            )
        except OSError as exc:
            raise RuntimeStarError(f"files.list failed: {exc}", line, col)

    def delete(args, line, col, interpreter):
        path = _project_path(args[0], "files.delete", line, col, interpreter)
        try:
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                import shutil
                shutil.rmtree(path)
            else:
                raise RuntimeStarError(f"files.delete path does not exist: {args[0]}", line, col)
        except OSError as exc:
            raise RuntimeStarError(f"files.delete failed: {exc}", line, col)
        return None

    return {
        "exists": _make_function("files.exists", 1, 1, exists),
        "read": _make_function("files.read", 1, 1, read),
        "write": _make_function("files.write", 2, 2, write),
        "create_folder": _make_function("files.create_folder", 1, 1, create_folder),
        "delete": _make_function("files.delete", 1, 1, delete),
        "list": _make_function("files.list", 1, 1, list_files),
    }


def _time_functions() -> dict[str, NativeFunction]:
    def wait(args, line, col, interpreter):
        seconds = _number(args[0], "time.wait", line, col)
        if seconds < 0 or seconds > MAX_WAIT_SECONDS:
            raise RuntimeStarError(f"time.wait must be between 0 and {MAX_WAIT_SECONDS} seconds", line, col)
        # Count wall-clock sleep time against step limits
        steps_consumed = int(seconds * 1000)
        interpreter.runtime.steps += steps_consumed
        if interpreter.runtime.steps > interpreter.runtime.max_steps:
            raise RuntimeStarError(
                f"Execution limit of {interpreter.runtime.max_steps} steps exceeded (possible infinite loop)",
                line,
                col,
            )
        time.sleep(seconds)
        return None

    return {
        "current_time": _make_function("time.current_time", 0, 0, lambda *_: time.strftime("%H:%M:%S")),
        "date": _make_function("time.date", 0, 0, lambda *_: time.strftime("%Y-%m-%d")),
        "wait": _make_function("time.wait", 1, 1, wait),
    }


def _console_functions() -> dict[str, NativeFunction]:
    def ask(args, line, col, _):
        prompt = _string(args[0], "console.ask", line, col) if args else ""
        try:
            return input(prompt)
        except EOFError:
            raise RuntimeStarError("No console input is available", line, col)
        except KeyboardInterrupt:
            raise RuntimeStarError("Console input was interrupted", line, col)
        except OSError as exc:
            raise RuntimeStarError(f"Console input failed: {exc}", line, col)

    return {
        "ask": _make_function("console.ask", 0, 1, ask),
    }


def _collection_functions() -> dict[str, NativeFunction]:
    def find(args, line, col, _):
        values = _list(args[0], "collections.find", line, col)
        return next((index for index, value in enumerate(values) if _deep_equal(value, args[1])), -1)

    def sort(args, line, col, _):
        values = _list(args[0], "collections.sort", line, col)
        if any(type(value) not in (int, float, str) for value in values):
            raise RuntimeStarError("collections.sort accepts only numbers or strings", line, col)
        if values and any(type(value) is not type(values[0]) for value in values):
            raise RuntimeStarError("collections.sort items must all have the same type", line, col)
        try:
            return sorted(values)
        except TypeError as exc:
            raise RuntimeStarError(f"collections.sort failed: {exc}", line, col)

    return {
        "sort": _make_function("collections.sort", 1, 1, sort),
        "find": _make_function("collections.find", 2, 2, find),
        "contains": _make_function("collections.contains", 2, 2, lambda args, line, col, _: find(args, line, col, _) >= 0),
        "first": _make_function("collections.first", 1, 1, lambda args, line, col, _: _first_last(args, "first", line, col, False)),
        "last": _make_function("collections.last", 1, 1, lambda args, line, col, _: _first_last(args, "last", line, col, True)),
    }


def _first_last(args, name: str, line: int, column: int, last: bool):
    values = _list(args[0], f"collections.{name}", line, column)
    if not values:
        raise RuntimeStarError(f"collections.{name} cannot be used with an empty list", line, column)
    return values[-1] if last else values[0]


MODULES: dict[str, Callable[[], dict[str, NativeFunction]]] = {
    "math": _math_functions,
    "random": _random_functions,
    "text": _text_functions,
    "json": _json_functions,
    "files": _file_functions,
    "time": _time_functions,
    "console": _console_functions,
    "collections": _collection_functions,
}


def load_module(name: str) -> ModuleNamespace:
    factory = MODULES.get(name)
    if factory is None:
        raise ValueError(f"Unknown STAR standard library module {name!r}")
    return ModuleNamespace(f"std:{name}", Environment(values=factory()))
