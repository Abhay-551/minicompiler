"""A small semantic-preserving AST optimization pass."""
from .ast_nodes import (
    Num, Bool, Neg, BinOp, Let, Assign, Print, If, While,
    Return, ExprStmt, Function,
)


def fold_expression(expr):
    if isinstance(expr, Neg):
        operand = fold_expression(expr.operand)
        if isinstance(operand, Num):
            return Num(-operand.value)
        expr.operand = operand
        return expr
    if isinstance(expr, BinOp):
        expr.left = fold_expression(expr.left)
        expr.right = fold_expression(expr.right)
        if isinstance(expr.left, Num) and isinstance(expr.right, Num):
            a, b = expr.left.value, expr.right.value
            if expr.op == "+":
                return Num(a + b)
            if expr.op == "-":
                return Num(a - b)
            if expr.op == "*":
                return Num(a * b)
            if expr.op == "/" and b != 0:
                return Num((abs(a) // abs(b)) * (-1 if (a < 0) != (b < 0) else 1))
            if expr.op == "==":
                return Num(int(a == b))
            if expr.op == "!=":
                return Num(int(a != b))
            if expr.op == "<":
                return Num(int(a < b))
            if expr.op == ">":
                return Num(int(a > b))
            if expr.op == "<=":
                return Num(int(a <= b))
            if expr.op == ">=":
                return Num(int(a >= b))
        return expr
    return expr


def optimize(program):
    def optimize_expr(expr):
        return fold_expression(expr)

    def optimize_body(body):
        result = []
        for statement in body:
            if isinstance(statement, Let):
                statement.expr = optimize_expr(statement.expr)
                result.append(statement)
            elif isinstance(statement, Assign):
                statement.expr = optimize_expr(statement.expr)
                result.append(statement)
            elif isinstance(statement, Print):
                statement.expr = optimize_expr(statement.expr)
                result.append(statement)
            elif isinstance(statement, Return):
                if statement.expr is not None:
                    statement.expr = optimize_expr(statement.expr)
                result.append(statement)
            elif isinstance(statement, ExprStmt):
                statement.expr = optimize_expr(statement.expr)
                result.append(statement)
            elif isinstance(statement, Function):
                statement.body = optimize_body(statement.body)
                result.append(statement)
            elif isinstance(statement, If):
                statement.cond = optimize_expr(statement.cond)
                then_body = optimize_body(statement.then_body)
                else_body = optimize_body(statement.else_body) if statement.else_body is not None else None
                if isinstance(statement.cond, (Num, Bool)):
                    result.extend(then_body if statement.cond.value else (else_body or []))
                    continue
                statement.then_body = then_body
                statement.else_body = else_body
                result.append(statement)
            elif isinstance(statement, While):
                statement.cond = optimize_expr(statement.cond)
                statement.body = optimize_body(statement.body)
                if isinstance(statement.cond, (Num, Bool)) and not statement.cond.value:
                    continue
                result.append(statement)
        return result

    program.body = optimize_body(program.body)
    return program
