import argparse
from collections.abc import Callable
from difflib import SequenceMatcher
from pathlib import Path
import sys

from . import __version__
from .errors import StarError
from .diagnostics import analyze
from .documentation import generate_standard_library_reference
from .formatter import format_program
from .interpreter import Interpreter
from .parser import parse


def _arguments(argv: list[str] | None) -> list[str]:
    values = list(sys.argv[1:] if argv is None else argv)
    commands = {"run", "check", "repl", "debug", "fmt", "analyze", "docs"}
    if values and values[0] not in commands and not values[0].startswith("-"):
        values.insert(0, "run")
    return values


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="star", description="Run STAR Language programs.")
    parser.add_argument("--version", action="version", version=f"STAR Language {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("run", "Run a STAR source file"),
        ("check", "Check syntax without executing"),
        ("debug", "Run a STAR source file with execution tracing"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("file", type=Path, help="STAR source file (.st)")
        if name in {"run", "debug"}:
            command.add_argument("--max-steps", type=int, default=100_000, help="Maximum execution steps (default: 100000)")
            if name == "run":
                command.add_argument("--trace", action="store_true", help="Trace statements and visible variable names")
    commands.add_parser("repl", help="Start the interactive STAR prompt")
    formatter = commands.add_parser("fmt", help="Format a STAR source file")
    formatter.add_argument("file", type=Path)
    group = formatter.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="Write formatted source back to the file")
    group.add_argument("--check", action="store_true", help="Exit 1 if formatting changes are needed")
    analyzer = commands.add_parser("analyze", help="Run basic static analysis")
    analyzer.add_argument("file", type=Path)
    docs = commands.add_parser("docs", help="Generate the standard library reference")
    docs.add_argument("--output", type=Path, help="Write the reference to this file instead of stdout")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(_arguments(argv))
    if args.command == "repl":
        return _repl()
    if args.command == "docs":
        content = generate_standard_library_reference()
        if args.output:
            try:
                args.output.write_text(content, encoding="utf-8")
            except OSError as exc:
                print(f"star: could not write documentation: {exc}", file=sys.stderr)
                return 2
        else:
            print(content, end="")
        return 0
    if args.command in {"run", "debug"} and args.max_steps < 1:
        print("star: --max-steps must be at least 1", file=sys.stderr)
        return 2
    try:
        source = args.file.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"star: file not found: {args.file}", file=sys.stderr)
        return 2
    except (OSError, UnicodeError) as exc:
        print(f"star: could not read {args.file}: {exc}", file=sys.stderr)
        return 2
    try:
        program = parse(source)
        if args.command == "check":
            diagnostics = analyze(program)
            _print_diagnostics(args.file, diagnostics)
            if any(diagnostic.severity == "error" for diagnostic in diagnostics):
                return 1
            print(f"Syntax OK: {args.file}")
            return 0
        if args.command == "analyze":
            diagnostics = analyze(program)
            _print_diagnostics(args.file, diagnostics)
            return 1 if any(diagnostic.severity == "error" for diagnostic in diagnostics) else 0
        if args.command == "fmt":
            formatted = format_program(source)
            if args.check:
                if formatted != source:
                    print(f"star: {args.file} needs formatting", file=sys.stderr)
                    return 1
                print(f"Formatted: {args.file}")
            elif args.write:
                try:
                    args.file.write_text(formatted, encoding="utf-8")
                except OSError as exc:
                    print(f"star: could not write formatted file: {exc}", file=sys.stderr)
                    return 2
            else:
                print(formatted, end="")
            return 0
        tracing = args.command == "debug" or getattr(args, "trace", False)
        Interpreter(
            max_steps=args.max_steps,
            project_root=args.file.resolve().parent,
            current_file=args.file.resolve(),
            trace=_trace_statement if tracing else None,
            name_resolver=_interactive_name_resolver() if sys.stdin.isatty() else None,
        ).execute(program)
        return 0
    except StarError as exc:
        print(f"star: {exc}", file=sys.stderr)
        if args.command == "debug" or getattr(args, "trace", False):
            for name, line, column in reversed(exc.frames):
                print(f"  in {name} (called at line {line}, column {column})", file=sys.stderr)
        return 1


def _trace_statement(statement, environment) -> None:
    scopes = []
    current = environment
    while current is not None:
        scopes.append(current.values)
        current = current.parent
    visible = {}
    for scope in reversed(scopes):
        visible.update(scope)
    values = []
    for name, value in sorted(visible.items()):
        if hasattr(value, "path") and hasattr(value, "environment"):
            displayed = f"<module {value.path}>"
        elif type(value).__name__ == "FunctionDef":
            displayed = "<action>"
        elif type(value).__name__ == "NativeFunction":
            displayed = "<native action>"
        else:
            displayed = Interpreter._format_value(value)
        values.append(f"{name}={displayed}")
    print(
        f"[trace] line {statement.line}: {type(statement).__name__}"
        + (f" | {', '.join(values)}" if values else ""),
        file=sys.stderr,
    )


def _print_diagnostics(path: Path, diagnostics) -> None:
    for diagnostic in diagnostics:
        print(
            f"{path}:{diagnostic.line}:{diagnostic.column}: "
            f"{diagnostic.severity} [{diagnostic.code}]: {diagnostic.message}",
            file=sys.stderr,
        )


def _repl() -> int:
    print(f"STAR Language {__version__} REPL. Enter 'exit' to quit.")
    interpreter = Interpreter(project_root=Path.cwd(), name_resolver=_interactive_name_resolver())
    pending: list[str] = []
    try:
        while True:
            line = input("... " if pending else "star> ")
            if not pending and line.strip().casefold() in {"exit", "quit"}:
                return 0
            pending.append(line)
            source = "\n".join(pending)
            try:
                program = parse(source)
            except StarError as exc:
                if _needs_more_input(exc):
                    continue
                print(f"star: {exc}", file=sys.stderr)
                pending.clear()
                continue
            pending.clear()
            try:
                interpreter.execute(program)
            except StarError as exc:
                print(f"star: {exc}", file=sys.stderr)
    except (EOFError, KeyboardInterrupt):
        print()
        return 0


def _needs_more_input(error: StarError) -> bool:
    if error.message == "Unterminated string literal":
        return True
    if error.message.startswith("Missing 'end' for "):
        return True
    return error.message in {
        "Expected 'end' before end of file",
        "Expected an expression",
        "Expected ']' after list items",
        "Expected '}' after dictionary entries",
        "Expected ')' after arguments",
        "Expected ')' after expression",
        "Expected ')' after parameters",
        "Expected '}' after dictionary entries",
    }


def _interactive_name_resolver() -> Callable[[str, set[str]], str | None]:
    def resolve(name: str, candidates: set[str]) -> str | None:
        ranked = sorted(
            (
                SequenceMatcher(None, name.casefold(), candidate.casefold()).ratio(),
                candidate,
            )
            for candidate in candidates
        )
        ranked.reverse()
        if not ranked or ranked[0][0] < 0.72:
            return None
        if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.08:
            return None

        suggestion = ranked[0][1]
        try:
            answer = input(
                f'Did you mean "{suggestion}"? Press y to use it for this run, or n to stop: '
            ).strip().casefold()
        except EOFError:
            return None
        return suggestion if answer in {"y", "yes"} else None

    return resolve
