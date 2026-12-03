from copy import deepcopy
from dataclasses import dataclass
import re
from typing import Callable

from .errors import RuntimeStarError
from .runtime import Environment, ModuleNamespace, NativeFunction, validate_value


@dataclass(frozen=True)
class NativeAction:
    callback: Callable[[list[object]], object]
    minimum_arguments: int
    maximum_arguments: int | None


class HostAPI:
    """Controlled registration and event bridge for embedding applications."""

    def __init__(self):
        self._modules: dict[str, dict[str, NativeAction]] = {}
        self._event_handlers: dict[str, list[Callable[[list[object]], object]]] = {}

    def register_module(self, name: str, actions: dict[str, NativeAction]) -> None:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise ValueError("Host module names must be simple identifiers")
        if name in {"math", "random", "text", "json", "files", "time", "collections", "console", "events"}:
            raise ValueError(f"Host module name {name!r} is reserved")
        if name in self._modules:
            raise ValueError(f"Host module {name!r} is already registered")
        for action_name, action in actions.items():
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", action_name):
                raise ValueError(f"Host action name {action_name!r} must be a simple identifier")
            if not isinstance(action, NativeAction):
                raise TypeError("Host actions must be NativeAction instances")
            if not callable(action.callback):
                raise TypeError("NativeAction callback must be callable")
            if type(action.minimum_arguments) is not int or action.minimum_arguments < 0:
                raise ValueError("Native action minimum_arguments cannot be negative")
            if action.maximum_arguments is not None and type(action.maximum_arguments) is not int:
                raise ValueError("Native action maximum_arguments must be an integer")
            if (
                action.maximum_arguments is not None
                and action.maximum_arguments < action.minimum_arguments
            ):
                raise ValueError("Native action maximum_arguments cannot be below minimum_arguments")
        self._modules[name] = dict(actions)

    def load_module(self, name: str, interpreter) -> ModuleNamespace:
        if name == "events":
            actions = self._event_actions(interpreter)
        else:
            actions = self._modules.get(name)
            if actions is None:
                raise RuntimeStarError(f"Host module {name!r} is not registered", 1, 1)
        namespace = Environment()
        for action_name, action in actions.items():
            namespace.values[action_name] = self._native_function(action_name, action)
        return ModuleNamespace(f"host:{name}", namespace)

    def bind_action(self, event: str, interpreter, action_name: str, line: int, column: int) -> None:
        function, _ = interpreter.environment.resolve(action_name, line, column)
        from .ast_nodes import FunctionDef
        if not isinstance(function, FunctionDef):
            raise RuntimeStarError(f"{action_name!r} is not an action", line, column)

        def invoke(arguments: list[object]) -> object:
            return interpreter.invoke_action(action_name, arguments)

        self._event_handlers.setdefault(event, []).append(invoke)

    def emit(self, event: str, arguments: list[object], line: int = 1, column: int = 1) -> list[object]:
        if type(event) is not str:
            raise RuntimeStarError("Event names must be strings", line, column)
        validate_value(arguments, line, column)
        results = []
        for handler in tuple(self._event_handlers.get(event, ())):
            try:
                result = handler(deepcopy(arguments))
            except RuntimeStarError:
                raise
            except Exception as exc:
                raise RuntimeStarError(f"Host event handler failed: {type(exc).__name__}: {exc}", line, column)
            validate_value(result, line, column)
            results.append(deepcopy(result))
        return results

    def _event_actions(self, interpreter) -> dict[str, NativeAction]:
        def bind(args: list[object]) -> object:
            event, action_name = args
            if type(event) is not str or type(action_name) is not str:
                raise RuntimeStarError("events.bind expects event and action names as strings", 1, 1)
            self.bind_action(event, interpreter, action_name, 1, 1)
            return None

        def emit(args: list[object]) -> object:
            event = args[0]
            if type(event) is not str:
                raise RuntimeStarError("events.emit expects an event name string", 1, 1)
            return self.emit(event, args[1:])

        return {
            "bind": NativeAction(bind, 2, 2),
            "emit": NativeAction(emit, 1, None),
        }

    @staticmethod
    def _native_function(name: str, action: NativeAction) -> NativeFunction:
        def invoke(arguments: list[object], line: int, column: int, _interpreter) -> object:
            maximum = action.maximum_arguments
            if len(arguments) < action.minimum_arguments or (maximum is not None and len(arguments) > maximum):
                expected = str(action.minimum_arguments) if maximum == action.minimum_arguments else (
                    f"{action.minimum_arguments} to {maximum}" if maximum is not None else f"at least {action.minimum_arguments}"
                )
                raise RuntimeStarError(f"Host action {name!r} expects {expected} argument(s)", line, column)
            for argument in arguments:
                validate_value(argument, line, column)
            try:
                result = action.callback(deepcopy(arguments))
            except RuntimeStarError:
                raise
            except Exception as exc:
                raise RuntimeStarError(f"Host action {name!r} failed: {type(exc).__name__}: {exc}", line, column)
            validate_value(result, line, column)
            return deepcopy(result)

        return NativeFunction(name, invoke)
