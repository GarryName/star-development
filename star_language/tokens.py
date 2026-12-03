from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    value: object
    line: int
    column: int
