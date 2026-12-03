from dataclasses import dataclass

from . import ast_nodes as ast


@dataclass(frozen=True)
class Diagnostic:
    severity: str
    code: str
    message: str
    line: int
    column: int


def analyze(statements: list[ast.Statement]) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    globals_ = {
        statement.name
        for statement in statements
        if isinstance(statement, (ast.Remember, ast.FunctionDef))
    }
    globals_.update(statement.alias for statement in statements if isinstance(statement, ast.Import))
    actions = {statement.name for statement in statements if isinstance(statement, ast.FunctionDef)}
    _analyze_block(statements, set(globals_), actions, diagnostics)
    return diagnostics


def _analyze_function(
    statement: ast.FunctionDef,
    definition_scope: set[str],
    actions: set[str],
    diagnostics: list[Diagnostic],
) -> None:
    default_scope = set(definition_scope)
    defaults = statement.defaults or [None] * len(statement.parameters)
    for name, default in zip(statement.parameters, defaults):
        if default is not None:
            _analyze_expr(default, default_scope, actions, diagnostics)
        default_scope.add(name)
    function_scope = definition_scope | set(statement.parameters) | _declared_names(statement.body)
    function_scope.add(statement.name)
    _analyze_block(statement.body, function_scope, actions, diagnostics)


def _declared_names(statements: list[ast.Statement]) -> set[str]:
    names: set[str] = set()
    for statement in statements:
        if isinstance(statement, ast.Remember):
            names.add(statement.name)
        elif isinstance(statement, ast.Import):
            names.add(statement.alias)
    return names


def _analyze_block(
    statements: list[ast.Statement],
    known: set[str],
    actions: set[str],
    diagnostics: list[Diagnostic],
    check_declarations: bool = True,
) -> None:
    declared_here: set[str] = set()
    for statement in statements:
        if isinstance(statement, ast.Remember):
            _analyze_expr(statement.value, known, actions, diagnostics)
            if check_declarations and statement.name in declared_here:
                diagnostics.append(Diagnostic("error", "duplicate-name", f"{statement.name!r} is declared more than once in this scope", statement.line, statement.column))
            declared_here.add(statement.name)
            known.add(statement.name)
        elif isinstance(statement, (ast.SetVariable, ast.Change)):
            _analyze_expr(statement.value, known, actions, diagnostics)
            if statement.name not in known:
                diagnostics.append(Diagnostic("warning", "unknown-name", f"{statement.name!r} may be undefined", statement.line, statement.column))
        elif isinstance(statement, ast.ChangeByTarget):
            _analyze_expr(statement.target, known, actions, diagnostics)
            _analyze_expr(statement.amount, known, actions, diagnostics)
        elif isinstance(statement, ast.AssignTarget):
            _analyze_expr(statement.target, known, actions, diagnostics)
            _analyze_expr(statement.value, known, actions, diagnostics)
        elif isinstance(statement, (ast.AddTo, ast.RemoveFrom)):
            _analyze_expr(statement.value, known, actions, diagnostics)
            _analyze_expr(statement.collection, known, actions, diagnostics)
        elif isinstance(statement, ast.Import):
            if check_declarations and statement.alias in declared_here:
                diagnostics.append(Diagnostic("error", "duplicate-name", f"{statement.alias!r} is declared more than once in this scope", statement.line, statement.column))
            declared_here.add(statement.alias)
            known.add(statement.alias)
        elif isinstance(statement, ast.Show):
            _analyze_expr(statement.value, known, actions, diagnostics)
        elif isinstance(statement, ast.Do):
            _analyze_expr(statement.call, known, actions, diagnostics)
        elif isinstance(statement, ast.If):
            _analyze_expr(statement.condition, known, actions, diagnostics)
            _analyze_block(statement.then_body, set(known), actions, diagnostics)
            _analyze_block(statement.otherwise_body, set(known), actions, diagnostics)
        elif isinstance(statement, ast.Repeat):
            _analyze_expr(statement.value, known, actions, diagnostics)
            loop_names = set(known)
            if statement.iterator:
                loop_names.add(statement.iterator)
            _analyze_block(statement.body, loop_names, actions, diagnostics)
        elif isinstance(statement, ast.FunctionDef):
            if check_declarations and statement.name in declared_here:
                diagnostics.append(Diagnostic("error", "duplicate-name", f"{statement.name!r} is declared more than once in this scope", statement.line, statement.column))
            declared_here.add(statement.name)
            known.add(statement.name)
            _analyze_function(statement, set(known), actions, diagnostics)
        elif isinstance(statement, ast.Return):
            _analyze_expr(statement.value, known, actions, diagnostics)
        elif isinstance(statement, ast.TryCatch):
            _analyze_block(statement.try_body, set(known), actions, diagnostics)
            handler_names = set(known)
            handler_names.add(statement.error_name)
            _analyze_block(statement.handler_body, handler_names, actions, diagnostics)


def _analyze_expr(expression: ast.Expr, known: set[str], actions: set[str], diagnostics: list[Diagnostic]) -> None:
    if isinstance(expression, ast.Variable):
        if expression.name not in known and expression.name not in actions:
            diagnostics.append(Diagnostic("warning", "unknown-name", f"{expression.name!r} may be undefined", expression.line, expression.column))
    elif isinstance(expression, ast.Template):
        for part in expression.parts:
            if not isinstance(part, str):
                _analyze_expr(part, known, actions, diagnostics)
    elif isinstance(expression, ast.Unary):
        _analyze_expr(expression.operand, known, actions, diagnostics)
    elif isinstance(expression, ast.Binary):
        _analyze_expr(expression.left, known, actions, diagnostics)
        _analyze_expr(expression.right, known, actions, diagnostics)
    elif isinstance(expression, ast.Call):
        if expression.namespace is not None:
            _analyze_expr(expression.namespace, known, actions, diagnostics)
        elif expression.name not in known and expression.name not in actions:
            diagnostics.append(Diagnostic("warning", "unknown-name", f"{expression.name!r} may be undefined", expression.line, expression.column))
        for argument in expression.arguments:
            _analyze_expr(argument, known, actions, diagnostics)
    elif isinstance(expression, ast.ListLiteral):
        for item in expression.elements:
            _analyze_expr(item, known, actions, diagnostics)
    elif isinstance(expression, ast.DictionaryLiteral):
        for _, value in expression.entries:
            _analyze_expr(value, known, actions, diagnostics)
    elif isinstance(expression, ast.Index):
        _analyze_expr(expression.collection, known, actions, diagnostics)
        _analyze_expr(expression.key, known, actions, diagnostics)
    elif isinstance(expression, ast.Property):
        _analyze_expr(expression.collection, known, actions, diagnostics)
