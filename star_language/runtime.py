from dataclasses import dataclass, field
import math
from typing import Callable

from .ast_nodes import FunctionDef
from .errors import RuntimeStarError

MAX_INTEGER_BITS = 64


@dataclass
class ModuleNamespace:
    path: str
    environment: "Environment"


@dataclass
class NativeFunction:
    name: str
    invoke: Callable[[list[object], int, int, object], object]


@dataclass
class Environment:
    parent: "Environment | None" = None
    values: dict[str, object] = field(default_factory=dict)
    name_resolver: Callable[[str, set[str]], str | None] | None = None
    name_corrections: dict[str, str] = field(default_factory=dict)

    def define(self, name: str, value: object, line: int, column: int) -> None:
        if name in self.values:
            raise RuntimeStarError(f"{name!r} is already defined in this scope", line, column)
        self.values[name] = value

    def get(self, name: str, line: int, column: int) -> object:
        environment = self._find_environment(name)
        if environment is not None:
            return environment.values[name]
        correction = self._correct_name(name)
        if correction is not None:
            corrected_name, environment = correction
            return environment.values[corrected_name]
        raise RuntimeStarError(f"Undefined variable or action {name!r}", line, column)

    def assign(self, name: str, value: object, line: int, column: int) -> None:
        environment = self._find_environment(name)
        corrected_name = name
        if environment is None:
            correction = self._correct_name(name)
            if correction is None:
                raise RuntimeStarError(f"Undefined variable {name!r}", line, column)
            corrected_name, environment = correction
        environment.values[corrected_name] = value

    def resolve(self, name: str, line: int, column: int) -> tuple[object, "Environment"]:
        environment = self._find_environment(name)
        corrected_name = name
        if environment is None:
            correction = self._correct_name(name)
            if correction is None:
                raise RuntimeStarError(f"Undefined variable or action {name!r}", line, column)
            corrected_name, environment = correction
        return environment.values[corrected_name], environment

    def _find_environment(self, name: str) -> "Environment | None":
        environment: Environment | None = self
        while environment is not None:
            if name in environment.values:
                return environment
            environment = environment.parent
        return None

    def _visible_names(self) -> set[str]:
        names: set[str] = set()
        environment: Environment | None = self
        while environment is not None:
            names.update(environment.values)
            environment = environment.parent
        return names

    def _root_environment(self) -> "Environment":
        environment = self
        while environment.parent is not None:
            environment = environment.parent
        return environment

    def _correct_name(self, name: str) -> tuple[str, "Environment"] | None:
        root = self._root_environment()
        corrected_name = root.name_corrections.get(name)
        if corrected_name is not None:
            environment = self._find_environment(corrected_name)
            if environment is not None:
                return corrected_name, environment
            del root.name_corrections[name]

        if root.name_resolver is None:
            return None
        corrected_name = root.name_resolver(name, self._visible_names())
        if corrected_name is None or corrected_name not in self._visible_names():
            return None
        environment = self._find_environment(corrected_name)
        if environment is None:
            return None
        root.name_corrections[name] = corrected_name
        return corrected_name, environment


def validate_value(value: object, line: int, column: int, seen: set[int] | None = None) -> None:
    visited = set() if seen is None else seen
    pending = [value]
    while pending:
        current = pending.pop()
        if type(current) is int:
            if current.bit_length() > MAX_INTEGER_BITS:
                raise RuntimeStarError("Integer outside the supported range", line, column)
            continue
        if type(current) is float:
            if not math.isfinite(current):
                raise RuntimeStarError("Floating-point values must be finite", line, column)
            continue
        if type(current) in (int, str, bool) or current is None:
            continue
        if type(current) not in (list, dict):
            raise RuntimeStarError(
                "Values must be integers, floating-point numbers, strings, booleans, null, lists, or dictionaries",
                line,
                column,
            )
        identity = id(current)
        if identity in visited:
            continue
        visited.add(identity)
        if type(current) is list:
            pending.extend(current)
        else:
            for key, item in current.items():
                if type(key) not in (str, int, float):
                    raise RuntimeStarError(f"Dictionary keys must be strings or numbers, got {type(key).__name__}", line, column)
                pending.append(item)


@dataclass
class Runtime:
    max_steps: int = 100_000
    steps: int = 0
    globals: Environment = field(default_factory=Environment)
    call_depth: int = 0

    def tick(self, line: int, column: int) -> None:
        self.steps += 1
        if self.steps > self.max_steps:
            raise RuntimeStarError(
                f"Execution limit of {self.max_steps} steps exceeded (possible infinite loop)",
                line,
                column,
            )

    def find_function(self, environment: Environment, name: str, line: int, column: int) -> FunctionDef:
        value = environment.get(name, line, column)
        if not isinstance(value, FunctionDef):
            raise RuntimeStarError(f"{name!r} is not an action", line, column)
        return value
