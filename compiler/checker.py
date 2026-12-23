"""Phase 3 - Semantic checker.

Rules:
  * a variable must be declared with `let` before it is used or assigned
  * a variable may not be declared twice
  * division by the literal 0 is rejected at compile time
Returns the set of declared variable names (needed by the C generator).
"""
from .errors import CompileError
from .ast_nodes import (Num, Var, Neg, Input, BinOp, Let, Assign, Print, If, While)


def check(program, filename="<input>"):
    declared = set()
    scopes = [{}]
    counter = {"value": 0}

    def resolve(name, line, column, usage="used before declaration"):
        for scope in reversed(scopes):
            if name in scope:
                return scope[name]
        raise CompileError(
            f"variable '{name}' {usage}",
            filename=filename,
            line=line,
            column=column,
            hint=f"Declare it with 'let {name} = value;'.",
        )

    def expr(e):
        if isinstance(e, (Num, Input)):
            return
        if isinstance(e, Var):
            e.name = resolve(e.name, e.line, e.column)
        elif isinstance(e, Neg):
            expr(e.operand)
        elif isinstance(e, BinOp):
            expr(e.left)
            expr(e.right)
            if e.op == "/" and isinstance(e.right, Num) and e.right.value == 0:
                raise CompileError(
                    "division by zero",
                    filename=filename,
                    line=e.line,
                    column=e.column,
                    hint="Use a non-zero divisor or guard the division at runtime.",
                )

    def stmts(body):
        for s in body:
            if isinstance(s, Let):
                expr(s.expr)
                if s.name in scopes[-1]:
                    raise CompileError(
                        f"variable '{s.name}' is already declared in this scope",
                        filename=filename,
                        line=s.line,
                        hint="Choose a different name or assign to the existing variable.",
                    )
                unique_name = s.name
                if len(scopes) > 1:
                    counter["value"] += 1
                    unique_name = f"{s.name}_{counter['value']}"
                scopes[-1][s.name] = unique_name
                declared.add(unique_name)
                s.name = unique_name
            elif isinstance(s, Assign):
                s.name = resolve(
                    s.name,
                    s.line,
                    getattr(s, "column", 0),
                    usage="assignment to undeclared variable",
                )
                expr(s.expr)
            elif isinstance(s, Print):
                expr(s.expr)
            elif isinstance(s, If):
                expr(s.cond)
                scopes.append({})
                stmts(s.then_body)
                scopes.pop()
                if s.else_body is not None:
                    scopes.append({})
                    stmts(s.else_body)
                    scopes.pop()
            elif isinstance(s, While):
                expr(s.cond)
                scopes.append({})
                stmts(s.body)
                scopes.pop()

    stmts(program.body)
    return declared
