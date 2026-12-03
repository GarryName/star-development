from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import time
from typing import TYPE_CHECKING, Callable

from star_language.ast_nodes import FunctionDef
from star_language.errors import StarError
from star_language.host import HostAPI
from star_language.interpreter import Interpreter
from star_language.parser import parse
from star_language.runtime import ModuleNamespace, NativeFunction, validate_value

from star_engine.scene.game_object import GameObject
from star_engine.scripting.engine_api import EngineBindings
from star_engine.scripting.errors import ScriptError

if TYPE_CHECKING:
    from star_engine.scripting.script_manager import ScriptManager


@dataclass(frozen=True, slots=True)
class CompiledScript:
    path: Path
    statements: list
    source: str
    parse_seconds: float


@dataclass(frozen=True, slots=True)
class ScriptMetrics:
    parse_seconds: float
    load_seconds: float
    initialization_seconds: float
    callback_seconds: float
    callback_count: int


class ScriptRuntime:
    """An isolated interpreter instance sharing only its manager's safe handles."""

    def __init__(
        self,
        manager: ScriptManager,
        compiled: CompiledScript,
        owner: GameObject | None,
        output: Callable[[object], None],
    ) -> None:
        self.manager = manager
        self.compiled = compiled
        self.owner = owner
        self.host_api = HostAPI()
        EngineBindings(manager, owner).register(self.host_api)
        self.interpreter = Interpreter(
            output=output,
            max_steps=manager.max_steps,
            project_root=manager.project_root,
            current_file=compiled.path,
            host_api=self.host_api,
        )
        self.closed = False
        self.execution_seconds = 0.0
        self.initialization_seconds = 0.0
        self.callback_seconds = 0.0
        self.load_seconds = 0.0
        self.callback_count = 0
        manager._register_runtime(self)
        try:
            self._execute_top_level()
        except Exception:
            manager._unregister_runtime(self)
            self.closed = True
            raise

    @property
    def filename(self) -> str:
        return str(self.compiled.path)

    @property
    def metrics(self) -> ScriptMetrics:
        return ScriptMetrics(
            self.compiled.parse_seconds,
            self.load_seconds,
            self.initialization_seconds,
            self.callback_seconds,
            self.callback_count,
        )

    def has_action(self, name: str) -> bool:
        return isinstance(self.interpreter.environment.values.get(name), FunctionDef)

    @property
    def public_variables(self) -> dict[str, object]:
        """Return a detached snapshot of STAR data declared at script scope."""
        return {
            name: deepcopy(value)
            for name, value in self.interpreter.environment.values.items()
            if not isinstance(value, (FunctionDef, ModuleNamespace, NativeFunction))
        }

    def set_public_variable(self, name: str, value: object) -> None:
        if self.closed:
            raise ScriptError(f"Script runtime is closed: {self.filename}")
        if not isinstance(name, str) or not name:
            raise TypeError("STAR variable name must be a non-empty string")
        values = self.interpreter.environment.values
        current = values.get(name)
        if name not in values or isinstance(current, (FunctionDef, ModuleNamespace, NativeFunction)):
            raise ScriptError(f"{self.filename}: {name!r} is not a public STAR variable")
        try:
            if type(current) is float and type(value) is int:
                value = float(value)
            validate_value(value, 1, 1)
            if not self._matches_variable_type(current, value):
                raise ValueError(f"value type must remain {self._variable_type_name(current)}")
        except (OverflowError, ValueError, StarError) as exc:
            raise ScriptError(f"{self.filename}: invalid value for {name!r}: {exc}") from exc
        values[name] = deepcopy(value)

    def invoke(self, action: str, *arguments: object, required: bool = False) -> object:
        if self.closed:
            raise ScriptError(f"Script runtime is closed: {self.filename}")
        candidate = self.interpreter.environment.values.get(action)
        if candidate is None:
            if required:
                raise ScriptError(f"{self.filename}: required action {action!r} is not defined")
            return None
        if not isinstance(candidate, FunctionDef):
            raise ScriptError(f"{self.filename}: {action!r} exists but is not an action")
        self.interpreter.runtime.steps = 0
        started = time.perf_counter()
        try:
            return self.interpreter.invoke_action(action, list(arguments))
        except StarError as exc:
            raise self._convert_error(exc) from exc
        finally:
            self.callback_count += 1
            elapsed = time.perf_counter() - started
            self.execution_seconds += elapsed
            self.callback_seconds += elapsed

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.manager._unregister_runtime(self)

    def _execute_top_level(self) -> None:
        self.interpreter.runtime.steps = 0
        started = time.perf_counter()
        try:
            self.interpreter.execute(self.compiled.statements)
        except StarError as exc:
            raise self._convert_error(exc) from exc
        finally:
            elapsed = time.perf_counter() - started
            self.execution_seconds += elapsed
            self.initialization_seconds += elapsed

    def _convert_error(self, error: StarError) -> ScriptError:
        source_path = error.source_path or self.filename
        location = f"{source_path}:{error.line}:{error.column}"
        frames = ""
        if error.frames:
            frames = "; action stack: " + " -> ".join(
                f"{name} ({line}:{column})" for name, line, column in error.frames
            )
        return ScriptError(f"{location}: {error.message}{frames}")

    @staticmethod
    def _variable_type_name(value: object) -> str:
        if type(value) is bool:
            return "boolean"
        if type(value) is int:
            return "integer"
        if type(value) is float:
            return "number"
        return type(value).__name__

    @classmethod
    def _matches_variable_type(cls, current: object, value: object) -> bool:
        if type(current) is float:
            return type(value) in (int, float)
        return type(current) is type(value)
