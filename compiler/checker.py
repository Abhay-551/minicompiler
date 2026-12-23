"""Phase 3 - Semantic checker.

Rules:
  * a variable must be declared with `let` before it is used or assigned
  * a variable may not be declared twice
  * division by the literal 0 is rejected at compile time
Returns the set of declared variable names (needed by the C generator).
"""
from .errors import CompileError
from .ast_nodes import (Num, Var, Neg, Input, BinOp, Let, Assign, Print, If, While)


def check(program):
    declared = set()

    def expr(e):
        if isinstance(e, (Num, Input)):
            return
        if isinstance(e, Var):
            if e.name not in declared:
                raise CompileError(f"Line {e.line}: variable '{e.name}' used before declaration")
        elif isinstance(e, Neg):
            expr(e.operand)
        elif isinstance(e, BinOp):
            expr(e.left)
            expr(e.right)
            if e.op == "/" and isinstance(e.right, Num) and e.right.value == 0:
                raise CompileError(f"Line {e.line}: division by zero")

    def stmts(body):
        for s in body:
            if isinstance(s, Let):
                expr(s.expr)
                if s.name in declared:
                    raise CompileError(f"Line {s.line}: variable '{s.name}' is already declared")
                declared.add(s.name)
            elif isinstance(s, Assign):
                if s.name not in declared:
                    raise CompileError(f"Line {s.line}: assignment to undeclared variable '{s.name}'")
                expr(s.expr)
            elif isinstance(s, Print):
                expr(s.expr)
            elif isinstance(s, If):
                expr(s.cond)
                stmts(s.then_body)
                if s.else_body is not None:
                    stmts(s.else_body)
            elif isinstance(s, While):
                expr(s.cond)
                stmts(s.body)

    stmts(program.body)
    return declared
