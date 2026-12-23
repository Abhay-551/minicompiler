"""AST node definitions (the tree the parser builds)."""
from dataclasses import dataclass
from typing import List, Optional, Any


# ---- expressions
@dataclass
class Num:
    value: int


@dataclass
class Var:
    name: str
    line: int
    column: int = 0


@dataclass
class Neg:
    operand: Any


@dataclass
class Input:
    line: int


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
class Program:
    body: List[Any]
