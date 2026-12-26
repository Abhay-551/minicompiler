"""AST node definitions (the tree the parser builds)."""
from dataclasses import dataclass
from typing import List, Optional, Any


# ---- expressions
@dataclass
class Num:
    value: int


@dataclass
class Bool:
    value: bool


@dataclass
class Var:
    name: str
    line: int
    column: int = 0


@dataclass
class Neg:
    operand: Any
    line: int = 0
    column: int = 0


@dataclass
class Input:
    line: int


@dataclass
class Call:
    name: str
    arguments: List[Any]
    line: int
    column: int = 0


@dataclass
class BinOp:
    op: str
    left: Any
    right: Any
    line: int = 0
    column: int = 0


# ---- statements
@dataclass
class Let:
    name: str
    expr: Any
    line: int
    column: int = 0
    type_name: Optional[str] = None


@dataclass
class Assign:
    name: str
    expr: Any
    line: int
    column: int = 0


@dataclass
class Print:
    expr: Any
    line: int


@dataclass
class If:
    cond: Any
    then_body: List[Any]
    else_body: Optional[List[Any]]
    line: int


@dataclass
class While:
    cond: Any
    body: List[Any]
    line: int


@dataclass
class Return:
    expr: Optional[Any]
    line: int


@dataclass
class ExprStmt:
    expr: Any
    line: int


@dataclass
class Parameter:
    name: str
    type_name: str
    line: int
    column: int


@dataclass
class Function:
    name: str
    parameters: List[Parameter]
    return_type: str
    body: List[Any]
    line: int
    column: int


@dataclass
class Program:
    body: List[Any]
