from dataclasses import dataclass


@dataclass(slots=True)
class Expr:
    line: int
    column: int


@dataclass(slots=True)
class Literal(Expr):
    value: object


@dataclass(slots=True)
class Variable(Expr):
    name: str


@dataclass(slots=True)
class Unary(Expr):
    operator: str
    operand: Expr


@dataclass(slots=True)
class Binary(Expr):
    left: Expr
    operator: str
    right: Expr


@dataclass(slots=True)
class Call(Expr):
    name: str
    arguments: list[Expr]
    namespace: Expr | None = None


@dataclass(slots=True)
class Template(Expr):
    parts: list[str | Expr]


@dataclass(slots=True)
class ListLiteral(Expr):
    elements: list[Expr]


@dataclass(slots=True)
class DictionaryLiteral(Expr):
    entries: list[tuple[str, Expr]]


@dataclass(slots=True)
class Index(Expr):
    collection: Expr
    key: Expr


@dataclass(slots=True)
class Property(Expr):
    collection: Expr
    name: str


@dataclass(slots=True)
class Statement:
    line: int
    column: int


@dataclass(slots=True)
class Remember(Statement):
    name: str
    value: Expr


@dataclass(slots=True)
class SetVariable(Statement):
    name: str
    value: Expr


@dataclass(slots=True)
class Change(Statement):
    name: str
    value: Expr


@dataclass(slots=True)
class ChangeByTarget(Statement):
    target: Expr
    amount: Expr


@dataclass(slots=True)
class AssignTarget(Statement):
    target: Expr
    value: Expr


@dataclass(slots=True)
class AddTo(Statement):
    value: Expr
    collection: Expr


@dataclass(slots=True)
class RemoveFrom(Statement):
    value: Expr
    collection: Expr


@dataclass(slots=True)
class Import(Statement):
    path: str
    alias: str


@dataclass(slots=True)
class Show(Statement):
    value: Expr


@dataclass(slots=True)
class If(Statement):
    condition: Expr
    then_body: list[Statement]
    otherwise_body: list[Statement]


@dataclass(slots=True)
class Repeat(Statement):
    mode: str
    value: Expr
    body: list[Statement]
    iterator: str | None = None


@dataclass(slots=True)
class FunctionDef(Statement):
    name: str
    parameters: list[str]
    body: list[Statement]
    defaults: list[Expr | None] = None


@dataclass(slots=True)
class Do(Statement):
    call: Call


@dataclass(slots=True)
class Return(Statement):
    value: Expr


@dataclass(slots=True)
class LoopControl(Statement):
    action: str


@dataclass(slots=True)
class TryCatch(Statement):
    try_body: list[Statement]
    error_name: str
    handler_body: list[Statement]
