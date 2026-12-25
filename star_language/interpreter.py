from pathlib import Path
import json
from typing import Callable

from . import ast_nodes as ast
from .errors import ParseError, RuntimeStarError
from .parser import parse
from .runtime import Environment, ModuleNamespace, Runtime, validate_value
from .runtime import NativeFunction
from .stdlib import MODULES as STANDARD_MODULES, load_module as load_standard_module
from .host import HostAPI


class _ReturnSignal(Exception):
    def __init__(self, value: object):
        self.value = value


class _LoopControlSignal(Exception):
    def __init__(self, action: str):
        self.action = action


class Interpreter:
    def __init__(
        self,
        output=None,
        max_steps: int = 100_000,
        project_root: Path | None = None,
        current_file: Path | None = None,
        trace=None,
        host_api: HostAPI | None = None,
        name_resolver: Callable[[str, set[str]], str | None] | None = None,
    ):
        if max_steps < 1:
            raise ValueError("max_steps must be at least 1")
        self.output = output if output is not None else self._print_value
        self.runtime = Runtime(max_steps=max_steps, globals=Environment(name_resolver=name_resolver))
        self.environment = self.runtime.globals
        self._setup_builtins()
        self._function_depth = 0
        self._loop_depth = 0
        self.project_root = (project_root or (current_file.parent if current_file else None))
        self.project_root = self.project_root.resolve() if self.project_root else None
        self._file_stack = [current_file.resolve()] if current_file else []
        self._module_cache: dict[Path, ModuleNamespace] = {}
        self._loading_modules: set[Path] = set()
        self._function_files: dict[int, Path] = {}
        self.trace = trace
        self.host_api = host_api
        self._current_location = (1, 1)

    def _setup_builtins(self) -> None:
        from .stdlib import load_module as load_standard_module
        from .runtime import NativeFunction

        def typeof_impl(args, line, col, _):
            value = args[0]
            if value is None:
                return "null"
            if value is True or value is False:
                return "boolean"
            if type(value) is int:
                return "integer"
            if type(value) is float:
                return "float"
            if type(value) is str:
                return "string"
            if type(value) is list:
                return "list"
            if type(value) is dict:
                return "dictionary"
            return type(value).__name__

        def len_impl(args, line, col, _):
            value = args[0]
            if type(value) in (str, list, dict):
                return len(value)
            raise RuntimeStarError(f"len() expects a string, list, or dictionary, got {type(value).__name__}", line, col)

        def map_impl(args, line, col, _):
            func = args[0]
            values = args[1]
            if type(values) is not list:
                raise RuntimeStarError("map() expects a list as second argument", line, col)
            if not isinstance(func, NativeFunction):
                raise RuntimeStarError("map() expects a native function as first argument", line, col)
            return [func.invoke([v], line, col, self) for v in values]

        def filter_impl(args, line, col, _):
            func = args[0]
            values = args[1]
            if type(values) is not list:
                raise RuntimeStarError("filter() expects a list as second argument", line, col)
            if not isinstance(func, NativeFunction):
                raise RuntimeStarError("filter() expects a native function as first argument", line, col)
            return [v for v in values if func.invoke([v], line, col, self)]

        # Load math module to get min/max/round native functions
        math_ns = load_standard_module("math")
        for name in ("min", "max", "round"):
            if name in math_ns.environment.values:
                self.environment.define(name, math_ns.environment.values[name], 1, 1)

        self.environment.define("typeof", NativeFunction("typeof", typeof_impl), 1, 1)
        self.environment.define("len", NativeFunction("len", len_impl), 1, 1)
        self.environment.define("map", NativeFunction("map", map_impl), 1, 1)
        self.environment.define("filter", NativeFunction("filter", filter_impl), 1, 1)

    def invoke_action(self, name: str, arguments: list[object]) -> object:
        call = ast.Call(1, 1, name, [ast.Literal(1, 1, value) for value in arguments])
        return self._call(call, self.environment)

    def execute(self, statements: list[ast.Statement]) -> None:
        try:
            self._execute_block(statements, self.environment)
        except RecursionError:
            line, column = self._current_location
            raise RuntimeStarError("Interpreter nesting exceeds the supported depth", line, column)

    def _execute_block(self, statements: list[ast.Statement], environment: Environment) -> None:
        for statement in statements:
            self._current_location = (statement.line, statement.column)
            self.runtime.tick(statement.line, statement.column)
            if self.trace is not None:
                self.trace(statement, environment)
            try:
                self._execute_statement(statement, environment)
            except RuntimeStarError as error:
                if error.source_path is None and self._file_stack:
                    error.source_path = str(self._file_stack[-1])
                raise

    def _execute_statement(self, statement: ast.Statement, environment: Environment) -> None:
        if isinstance(statement, ast.Remember):
            value = self._evaluate(statement.value, environment)
            validate_value(value, statement.line, statement.column)
            environment.define(statement.name, value, statement.line, statement.column)
        elif isinstance(statement, ast.SetVariable):
            value = self._evaluate(statement.value, environment)
            validate_value(value, statement.line, statement.column)
            environment.assign(statement.name, value, statement.line, statement.column)
        elif isinstance(statement, ast.Change):
            current = environment.get(statement.name, statement.line, statement.column)
            change = self._evaluate(statement.value, environment)
            if type(current) not in (int, float) or type(change) not in (int, float):
                raise RuntimeStarError("'change by' requires numeric values", statement.line, statement.column)
            environment.assign(
                statement.name,
                self._numeric_result(current + change, statement.line, statement.column),
                statement.line,
                statement.column,
            )
        elif isinstance(statement, ast.ChangeByTarget):
            current, assign = self._target_reference(statement.target, environment, statement)
            amount = self._evaluate(statement.amount, environment)
            if type(current) not in (int, float) or type(amount) not in (int, float):
                raise RuntimeStarError("'change by' requires numeric values", statement.line, statement.column)
            assign(self._numeric_result(current + amount, statement.line, statement.column))
        elif isinstance(statement, ast.AssignTarget):
            value = self._evaluate(statement.value, environment)
            validate_value(value, statement.line, statement.column)
            self._assign_target(statement.target, value, environment, statement)
        elif isinstance(statement, ast.AddTo):
            collection = self._evaluate(statement.collection, environment)
            value = self._evaluate(statement.value, environment)
            validate_value(value, statement.line, statement.column)
            if type(collection) is not list:
                raise RuntimeStarError("'add ... to' requires a list", statement.line, statement.column)
            collection.append(value)
        elif isinstance(statement, ast.RemoveFrom):
            collection = self._evaluate(statement.collection, environment)
            value = self._evaluate(statement.value, environment)
            if type(collection) is not list:
                raise RuntimeStarError("'remove ... from' requires a list", statement.line, statement.column)
            match = next(
                (
                    index for index, item in enumerate(collection)
                    if self._deep_equal(item, value, set())
                ),
                None,
            )
            if match is None:
                raise RuntimeStarError("Value was not found in the list", statement.line, statement.column)
            del collection[match]
        elif isinstance(statement, ast.Import):
            namespace = self._load_module(statement, environment)
            environment.define(statement.alias, namespace, statement.line, statement.column)
        elif isinstance(statement, ast.Show):
            self.output(self._evaluate(statement.value, environment))
        elif isinstance(statement, ast.If):
            condition = self._evaluate(statement.condition, environment)
            self._require_bool(condition, statement)
            body = statement.then_body if condition else statement.otherwise_body
            self._execute_block(body, environment)
        elif isinstance(statement, ast.Repeat):
            self._repeat(statement, environment)
        elif isinstance(statement, ast.FunctionDef):
            environment.define(statement.name, statement, statement.line, statement.column)
            if self._file_stack:
                self._function_files[id(statement)] = self._file_stack[-1]
        elif isinstance(statement, ast.Do):
            self._call(statement.call, environment)
        elif isinstance(statement, ast.Return):
            if not self._function_depth:
                raise RuntimeStarError("'return' can only be used inside an action", statement.line, statement.column)
            raise _ReturnSignal(self._evaluate(statement.value, environment))
        elif isinstance(statement, ast.LoopControl):
            if not self._loop_depth:
                raise RuntimeStarError(f"'{statement.action} repeating' can only be used inside a loop", statement.line, statement.column)
            raise _LoopControlSignal(statement.action)
        elif isinstance(statement, ast.TryCatch):
            try:
                self._execute_block(statement.try_body, environment)
            except RuntimeStarError as error:
                details = {
                    "kind": type(error).__name__,
                    "message": error.message,
                    "line": error.line,
                    "column": error.column,
                    "stack": [f"{name} at line {line}, column {column}" for name, line, column in error.frames],
                }
                handler_environment = Environment(parent=environment)
                handler_environment.define(statement.error_name, details, statement.line, statement.column)
                self._execute_block(statement.handler_body, handler_environment)
        else:
            raise RuntimeStarError("Unsupported statement", statement.line, statement.column)

    def _repeat(self, statement: ast.Repeat, environment: Environment) -> None:
        if statement.mode == "for_range":
            start_expr, end_expr = statement.value[0], statement.value[1]
            start_value = self._evaluate(start_expr, environment)
            end_value = self._evaluate(end_expr, environment)
            if type(start_value) is not int or type(end_value) is not int:
                raise RuntimeStarError("Range bounds must be integers", statement.line, statement.column)
            for i in range(start_value, end_value + 1):
                self.runtime.tick(statement.line, statement.column)
                iteration_environment = Environment(parent=environment)
                iteration_environment.define(statement.iterator, i, statement.line, statement.column)
                self._loop_depth += 1
                try:
                    self._execute_block(statement.body, iteration_environment)
                except _LoopControlSignal as signal:
                    if signal.action in ("stop", "break"):
                        break
                    if signal.action == "continue":
                        continue
                finally:
                    self._loop_depth -= 1
            return
        if statement.mode == "for_each":
            collection = self._evaluate(statement.value, environment)
            if type(collection) is list:
                items = list(collection)
            elif type(collection) is dict:
                items = list(collection.keys())
            else:
                raise RuntimeStarError("'repeat for each' requires a list or dictionary", statement.line, statement.column)
            if statement.iterator is None:
                raise RuntimeStarError("Collection loop is missing its iteration variable", statement.line, statement.column)
            for item in items:
                self.runtime.tick(statement.line, statement.column)
                iteration_environment = Environment(parent=environment)
                iteration_environment.define(statement.iterator, item, statement.line, statement.column)
                self._loop_depth += 1
                try:
                    self._execute_block(statement.body, iteration_environment)
                except _LoopControlSignal as signal:
                    if signal.action in ("stop", "break"):
                        break
                    if signal.action == "continue":
                        continue
                finally:
                    self._loop_depth -= 1
            return
        if statement.mode == "times":
            count = self._evaluate(statement.value, environment)
            if type(count) is not int or count < 0:
                raise RuntimeStarError("Repetition count must be a non-negative integer", statement.line, statement.column)
            for _ in range(count):
                self.runtime.tick(statement.line, statement.column)
                self._loop_depth += 1
                try:
                    self._execute_block(statement.body, environment)
                except _LoopControlSignal as signal:
                    if signal.action in ("stop", "break"):
                        break
                    if signal.action == "continue":
                        continue
                finally:
                    self._loop_depth -= 1
            return
        while True:
            condition = self._evaluate(statement.value, environment)
            self._require_bool(condition, statement)
            should_continue = condition if statement.mode == "while" else not condition
            if not should_continue:
                break
            self.runtime.tick(statement.line, statement.column)
            self._loop_depth += 1
            try:
                self._execute_block(statement.body, environment)
            except _LoopControlSignal as signal:
                if signal.action in ("stop", "break"):
                    break
                if signal.action == "continue":
                    continue
            finally:
                self._loop_depth -= 1

    def _evaluate(self, expression: ast.Expr, environment: Environment) -> object:
        if isinstance(expression, ast.Literal):
            validate_value(expression.value, expression.line, expression.column)
            return expression.value
        if isinstance(expression, ast.Variable):
            return environment.get(expression.name, expression.line, expression.column)
        if isinstance(expression, ast.Call):
            value = self._call(expression, environment)
            validate_value(value, expression.line, expression.column)
            return value
        if isinstance(expression, ast.Template):
            return "".join(
                part if isinstance(part, str) else self._format_value(self._evaluate(part, environment))
                for part in expression.parts
            )
        if isinstance(expression, ast.ListLiteral):
            result = [self._evaluate(element, environment) for element in expression.elements]
            validate_value(result, expression.line, expression.column)
            return result
        if isinstance(expression, ast.DictionaryLiteral):
            result = {key: self._evaluate(value, environment) for key, value in expression.entries}
            validate_value(result, expression.line, expression.column)
            return result
        if isinstance(expression, ast.Index):
            collection = self._evaluate(expression.collection, environment)
            key = self._evaluate(expression.key, environment)
            return self._get_index(collection, key, expression)
        if isinstance(expression, ast.Property):
            collection = self._evaluate(expression.collection, environment)
            if isinstance(collection, ModuleNamespace):
                return collection.environment.get(expression.name, expression.line, expression.column)
            if type(collection) is not dict:
                raise RuntimeStarError("Properties can only be read from dictionaries", expression.line, expression.column)
            if expression.name not in collection:
                raise RuntimeStarError(f"Dictionary has no key {expression.name!r}", expression.line, expression.column)
            return collection[expression.name]
        if isinstance(expression, ast.Unary):
            value = self._evaluate(expression.operand, environment)
            if expression.operator == "not":
                if type(value) is not bool:
                    raise RuntimeStarError("'not' requires a boolean", expression.line, expression.column)
                return not value
            if type(value) not in (int, float):
                raise RuntimeStarError("Unary arithmetic requires a number", expression.line, expression.column)
            return value if expression.operator == "+" else -value
        if isinstance(expression, ast.Binary):
            left = self._evaluate(expression.left, environment)
            if expression.operator == "and":
                if type(left) is not bool:
                    raise RuntimeStarError("'AND' requires boolean operands", expression.line, expression.column)
                return left and self._boolean(self._evaluate(expression.right, environment), expression)
            if expression.operator == "or":
                if type(left) is not bool:
                    raise RuntimeStarError("'OR' requires boolean operands", expression.line, expression.column)
                return left or self._boolean(self._evaluate(expression.right, environment), expression)
            right = self._evaluate(expression.right, environment)
            return self._binary(expression, left, right)
        raise RuntimeStarError("Unsupported expression", expression.line, expression.column)

    def _assign_target(
        self,
        target: ast.Expr,
        value: object,
        environment: Environment,
        statement: ast.Statement,
    ) -> None:
        if isinstance(target, ast.Variable):
            environment.assign(target.name, value, target.line, target.column)
            return
        if isinstance(target, ast.Property):
            collection = self._evaluate(target.collection, environment)
            if type(collection) is not dict:
                raise RuntimeStarError("Properties can only be updated on dictionaries", target.line, target.column)
            if target.name not in collection:
                raise RuntimeStarError(f"Dictionary has no key {target.name!r}", target.line, target.column)
            collection[target.name] = value
            return
        if isinstance(target, ast.Index):
            collection = self._evaluate(target.collection, environment)
            key = self._evaluate(target.key, environment)
            if type(collection) is list:
                if type(key) is not int:
                    raise RuntimeStarError("List indices must be integers", target.line, target.column)
                if key < 0 or key >= len(collection):
                    raise RuntimeStarError(f"List index {key} is out of range", target.line, target.column)
                collection[key] = value
                return
            if type(collection) is dict:
                if type(key) is not str:
                    raise RuntimeStarError("Dictionary indices must be strings", target.line, target.column)
                if key not in collection:
                    raise RuntimeStarError(f"Dictionary has no key {key!r}", target.line, target.column)
                collection[key] = value
                return
            raise RuntimeStarError("Only lists and dictionaries can be updated by index", target.line, target.column)
        raise RuntimeStarError("Assignment target must be a variable, list index, or dictionary property", statement.line, statement.column)

    def _target_reference(
        self,
        target: ast.Expr,
        environment: Environment,
        statement: ast.Statement,
    ) -> tuple[object, Callable[[object], None]]:
        if isinstance(target, ast.Variable):
            current = environment.get(target.name, target.line, target.column)
            return current, lambda value: environment.assign(target.name, value, target.line, target.column)
        if isinstance(target, ast.Property):
            collection = self._evaluate(target.collection, environment)
            if type(collection) is not dict:
                raise RuntimeStarError("Properties can only be updated on dictionaries", target.line, target.column)
            if target.name not in collection:
                raise RuntimeStarError(f"Dictionary has no key {target.name!r}", target.line, target.column)
            return collection[target.name], lambda value: collection.__setitem__(target.name, value)
        if isinstance(target, ast.Index):
            collection = self._evaluate(target.collection, environment)
            key = self._evaluate(target.key, environment)
            if type(collection) is list:
                if type(key) is not int:
                    raise RuntimeStarError("List indices must be integers", target.line, target.column)
                if key < -len(collection) or key >= len(collection):
                    raise RuntimeStarError(f"List index {key} is out of range", target.line, target.column)
                return collection[key], lambda value: collection.__setitem__(key, value)
            if type(collection) is dict:
                if type(key) is not str:
                    raise RuntimeStarError("Dictionary indices must be strings", target.line, target.column)
                if key not in collection:
                    raise RuntimeStarError(f"Dictionary has no key {key!r}", target.line, target.column)
                return collection[key], lambda value: collection.__setitem__(key, value)
            raise RuntimeStarError("Only lists and dictionaries can be updated by index", target.line, target.column)
        raise RuntimeStarError("Assignment target must be a variable, list index, or dictionary property", statement.line, statement.column)

    @staticmethod
    def _get_index(collection: object, key: object, expression: ast.Expr) -> object:
        if type(collection) is list:
            if type(key) is not int:
                raise RuntimeStarError("List indices must be integers", expression.line, expression.column)
            if key < 0 or key >= len(collection):
                raise RuntimeStarError(f"List index {key} is out of range", expression.line, expression.column)
            return collection[key]
        if type(collection) is dict:
            if type(key) is not str:
                raise RuntimeStarError("Dictionary indices must be strings", expression.line, expression.column)
            if key not in collection:
                raise RuntimeStarError(f"Dictionary has no key {key!r}", expression.line, expression.column)
            return collection[key]
        raise RuntimeStarError("Only lists and dictionaries can be indexed", expression.line, expression.column)

    def _binary(self, expression: ast.Binary, left: object, right: object) -> object:
        operator = expression.operator
        if operator in ("is equal to", "is not equal to"):
            if type(left) is not type(right) and not (
                type(left) in (int, float) and type(right) in (int, float)
            ):
                raise RuntimeStarError(
                    f"Cannot compare {type(left).__name__} and {type(right).__name__}",
                    expression.line,
                    expression.column,
                )
            equal = self._deep_equal(left, right, set())
            return equal if operator == "is equal to" else not equal
        if operator.startswith("is "):
            if type(left) not in (int, float) or type(right) not in (int, float):
                raise RuntimeStarError("Ordered comparisons require numeric values", expression.line, expression.column)
            comparisons = {
                "is greater than": left > right,
                "is less than": left < right,
                "is greater than or equal to": left >= right,
                "is less than or equal to": left <= right,
            }
            return comparisons[operator]
        if operator == "+" and type(left) is str and type(right) is str:
            return left + right
        if type(left) not in (int, float) or type(right) not in (int, float):
            raise RuntimeStarError(f"Operator {operator!r} requires numeric operands", expression.line, expression.column)
        try:
            if operator == "+":
                result = left + right
            elif operator == "-":
                result = left - right
            elif operator == "*":
                result = left * right
            elif operator == "/":
                if right == 0:
                    raise RuntimeStarError("Division by zero", expression.line, expression.column)
                result = left / right
            elif operator == "%":
                if right == 0:
                    raise RuntimeStarError("Modulo by zero", expression.line, expression.column)
                result = left % right
            elif operator == "div":
                if right == 0:
                    raise RuntimeStarError("Integer division by zero", expression.line, expression.column)
                result = left // right
            else:
                raise RuntimeStarError(f"Unknown operator {operator!r}", expression.line, expression.column)
        except OverflowError:
            raise RuntimeStarError("Numeric result is outside the supported range", expression.line, expression.column)
        return self._numeric_result(result, expression.line, expression.column)

    @staticmethod
    def _numeric_result(value: object, line: int, column: int) -> object:
        validate_value(value, line, column)
        return value

    @classmethod
    def _deep_equal(cls, left: object, right: object, seen: set[tuple[int, int]]) -> bool:
        # Numeric types (int/float) should compare by value, not type
        if type(left) in (int, float) and type(right) in (int, float):
            return left == right
        if type(left) is not type(right):
            return False
        if type(left) not in (list, dict):
            return left == right
        pair = (id(left), id(right))
        if pair in seen:
            return True
        seen.add(pair)
        try:
            if type(left) is list:
                return len(left) == len(right) and all(
                    cls._deep_equal(left_item, right_item, seen)
                    for left_item, right_item in zip(left, right)
                )
            return left.keys() == right.keys() and all(
                cls._deep_equal(left[key], right[key], seen) for key in left
            )
        finally:
            seen.discard(pair)

    def _call(self, call: ast.Call, environment: Environment) -> object:
        if call.namespace is not None:
            namespace = self._evaluate(call.namespace, environment)
            if not isinstance(namespace, ModuleNamespace):
                raise RuntimeStarError("Qualified action calls require a module namespace", call.line, call.column)
            function, defining_environment = namespace.environment.resolve(call.name, call.line, call.column)
        else:
            function, defining_environment = environment.resolve(call.name, call.line, call.column)
        if not isinstance(function, ast.FunctionDef):
            if isinstance(function, NativeFunction):
                result = function.invoke(
                    [self._evaluate(argument, environment) for argument in call.arguments],
                    call.line,
                    call.column,
                    self,
                )
                validate_value(result, call.line, call.column)
                return result
            raise RuntimeStarError(f"{call.name!r} is not an action", call.line, call.column)
        defaults = function.defaults or [None] * len(function.parameters)
        required = sum(default is None for default in defaults)
        if len(call.arguments) < required or len(call.arguments) > len(function.parameters):
            raise RuntimeStarError(
                f"Action {call.name!r} expects {required} to {len(function.parameters)} argument(s), got {len(call.arguments)}",
                call.line,
                call.column,
            )
        if self.runtime.call_depth >= 200:
            raise RuntimeStarError("Maximum action call depth exceeded", call.line, call.column)
        values = [self._evaluate(argument, environment) for argument in call.arguments]
        local = Environment(parent=defining_environment)
        for index, name in enumerate(function.parameters):
            if index < len(values):
                value = values[index]
            else:
                default = defaults[index]
                if default is None:
                    raise RuntimeStarError(f"Missing argument {name!r}", call.line, call.column)
                value = self._evaluate(default, local)
            validate_value(value, call.line, call.column)
            local.define(name, value, call.line, call.column)
        self.runtime.call_depth += 1
        self._function_depth += 1
        function_path = self._function_files.get(id(function))
        pushed_path = function_path is not None and (
            not self._file_stack or self._file_stack[-1] != function_path
        )
        if pushed_path:
            self._file_stack.append(function_path)
        try:
            self._execute_block(function.body, local)
        except _ReturnSignal as returned:
            return returned.value
        except RuntimeStarError as error:
            error.add_frame(function.name, call.line, call.column)
            raise
        finally:
            if pushed_path:
                self._file_stack.pop()
            self.runtime.call_depth -= 1
            self._function_depth -= 1
        return None

    @classmethod
    def _format_value(cls, value: object, active: set[int] | None = None) -> str:
        if value is None:
            return "nothing"
        if value is True:
            return "yes"
        if value is False:
            return "no"
        if active is None:
            active = set()
        if type(value) is list:
            identity = id(value)
            if identity in active:
                return "<cycle>"
            active.add(identity)
            try:
                return "[" + ", ".join(cls._format_value(item, active) for item in value) + "]"
            finally:
                active.remove(identity)
        if type(value) is dict:
            identity = id(value)
            if identity in active:
                return "<cycle>"
            active.add(identity)
            try:
                return "{" + ", ".join(
                    f"{key}: {cls._format_value(item, active)}" for key, item in value.items()
                ) + "}"
            finally:
                active.remove(identity)
        return str(value)

    @classmethod
    def _json_safe(cls, value: object, active: set[int] | None = None) -> object:
        if type(value) not in (list, dict):
            return value
        if active is None:
            active = set()
        identity = id(value)
        if identity in active:
            return "<cycle>"
        active.add(identity)
        try:
            if type(value) is list:
                return [cls._json_safe(item, active) for item in value]
            return {key: cls._json_safe(item, active) for key, item in value.items()}
        finally:
            active.remove(identity)

    @staticmethod
    def _print_value(value: object) -> None:
        if value is None:
            print("nothing")
        elif value is True:
            print("yes")
        elif value is False:
            print("no")
        elif type(value) in (list, dict):
            print(json.dumps(
                Interpreter._json_safe(value),
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ).replace("true", "yes").replace("false", "no").replace("null", "nothing"))
        else:
            print(value)

    def _load_module(self, statement: ast.Import, environment: Environment) -> ModuleNamespace:
        if statement.path.startswith("host:"):
            if self.host_api is None:
                raise RuntimeStarError("No host API is configured for this interpreter", statement.line, statement.column)
            return self.host_api.load_module(statement.path[5:], self)
        if statement.path.startswith("std:"):
            name = statement.path[4:]
            if name not in STANDARD_MODULES:
                raise RuntimeStarError(f"Unknown STAR standard library module {name!r}", statement.line, statement.column)
            return load_standard_module(name)
        requested = Path(statement.path)
        if requested.is_absolute() or requested.suffix.casefold() != ".st":
            raise RuntimeStarError("Module imports must use a relative .st path", statement.line, statement.column)
        if not self._file_stack:
            raise RuntimeStarError("Module imports require a source file path", statement.line, statement.column)
        root = self.project_root or self._file_stack[0].parent
        module_path = (self._file_stack[-1].parent / requested).resolve()
        try:
            module_path.relative_to(root)
        except ValueError:
            raise RuntimeStarError("Module path escapes the project directory", statement.line, statement.column)
        if not module_path.is_file():
            raise RuntimeStarError(f"Module file not found: {statement.path}", statement.line, statement.column)
        cached = self._module_cache.get(module_path)
        if cached is not None:
            return cached
        if module_path in self._loading_modules:
            chain = " -> ".join(path.name for path in [*self._file_stack, module_path])
            raise RuntimeStarError(f"Circular module import detected: {chain}", statement.line, statement.column)
        self._loading_modules.add(module_path)
        try:
            try:
                source = module_path.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                raise RuntimeStarError(f"Could not read module {statement.path}: {exc}", statement.line, statement.column)
            try:
                program = parse(source)
            except ParseError as exc:
                error = RuntimeStarError(
                    f"Invalid module {statement.path}: {exc.message}",
                    exc.line,
                    exc.column,
                )
                error.source_path = str(module_path)
                raise error
            module_environment = Environment(
                name_resolver=self.environment.name_resolver,
                name_corrections=self.environment.name_corrections,
            )
            namespace = ModuleNamespace(str(module_path), module_environment)
            self._file_stack.append(module_path)
            try:
                self._execute_block(program, module_environment)
            finally:
                self._file_stack.pop()
            self._module_cache[module_path] = namespace
            return namespace
        finally:
            self._loading_modules.remove(module_path)

    @staticmethod
    def _boolean(value: object, expression: ast.Expr) -> bool:
        if type(value) is not bool:
            raise RuntimeStarError("Logical operators require boolean operands", expression.line, expression.column)
        return value

    @staticmethod
    def _require_bool(value: object, statement: ast.Statement) -> None:
        if type(value) is not bool:
            raise RuntimeStarError("Condition must evaluate to a boolean", statement.line, statement.column)
