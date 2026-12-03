class StarError(Exception):
    """A user-facing STAR error with a source location."""

    def __init__(self, message: str, line: int = 1, column: int = 1):
        self.message = message
        self.line = line
        self.column = column
        self.frames: list[tuple[str, int, int]] = []
        self.source_path: str | None = None
        super().__init__(f"line {line}, column {column}: {message}")

    def add_frame(self, action: str, line: int, column: int) -> None:
        self.frames.append((action, line, column))


class LexerError(StarError):
    pass


class ParseError(StarError):
    pass


class RuntimeStarError(StarError):
    pass
