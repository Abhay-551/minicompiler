"""Name and type analysis for Mini programs."""
from dataclasses import dataclass, field

from .errors import CompileError
from .ast_nodes import (
    Num, Bool, Var, Neg, Input, Call, BinOp, Let, Assign, Print, If, While,
    Return, ExprStmt, Function,
)


@dataclass
class FunctionInfo:
    node: Function
    locals: set = field(default_factory=set)
    parameter_names: list = field(default_factory=list)


@dataclass
class Analysis:
    globals: set = field(default_factory=set)
    functions: dict = field(default_factory=dict)
    types: dict = field(default_factory=dict)
    function_signatures: dict = field(default_factory=dict)


def check(program, filename="<input>"):
    analysis = Analysis()
    signatures = {}

    def fail(message, line, column=0, hint=None):
        raise CompileError(message, filename=filename, line=line, column=column or None, hint=hint)

    for node in program.body:
        if not isinstance(node, Function):
            continue
        if node.name in signatures:
            fail(f"function '{node.name}' is already declared", node.line, node.column)
        parameter_types = [parameter.type_name for parameter in node.parameters]
        if any(t not in ("int", "bool") for t in parameter_types):
            fail("function parameters must use 'int' or 'bool' types", node.line, node.column)
        if node.return_type not in ("int", "bool", "void"):
            fail("function return type must be 'int', 'bool', or 'void'", node.line, node.column)
        signatures[node.name] = (parameter_types, node.return_type)
        analysis.functions[node.name] = FunctionInfo(node)
    analysis.function_signatures = signatures

    def check_function(function):
        info = analysis.functions[function.name]
        scopes = [{}]
        counter = [0]
        for parameter in function.parameters:
            if parameter.name in scopes[-1]:
                fail(f"duplicate parameter '{parameter.name}'", parameter.line, parameter.column)
            internal = parameter.name
            scopes[-1][parameter.name] = (internal, parameter.type_name)
            info.parameter_names.append(internal)
            info.locals.add(internal)
            analysis.types[(function.name, internal)] = parameter.type_name

        def resolve(name, line, column):
            for scope in reversed(scopes):
                if name in scope:
                    return scope[name]
            fail(
                f"variable '{name}' used before declaration",
                line,
                column,
                f"Declare it with 'let {name} = value;' before using it.",
            )

        def expression(expr):
            if isinstance(expr, Num):
                return "int"
            if isinstance(expr, Bool):
                return "bool"
            if isinstance(expr, Input):
                return "int"
            if isinstance(expr, Var):
                expr.name, var_type = resolve(expr.name, expr.line, expr.column)
                return var_type
            if isinstance(expr, Neg):
                operand_type = expression(expr.operand)
                if operand_type != "int":
                    fail("unary '-' requires an int value", expr.line, expr.column)
                return "int"
            if isinstance(expr, Call):
                signature = signatures.get(expr.name)
                if signature is None:
                    fail(f"unknown function '{expr.name}'", expr.line, expr.column)
                parameter_types, return_type = signature
                if len(expr.arguments) != len(parameter_types):
                    fail(
                        f"function '{expr.name}' expects {len(parameter_types)} argument(s), got {len(expr.arguments)}",
                        expr.line,
                        expr.column,
                    )
                for argument, expected in zip(expr.arguments, parameter_types):
                    actual = expression(argument)
                    if actual != expected:
                        fail(f"argument type mismatch for '{expr.name}': expected {expected}, got {actual}", expr.line, expr.column)
                return return_type
            if isinstance(expr, BinOp):
                left_type = expression(expr.left)
                right_type = expression(expr.right)
                if expr.op in ("+", "-", "*", "/"):
                    if left_type != "int" or right_type != "int":
                        fail(f"operator '{expr.op}' requires int operands", expr.line, expr.column)
                    if expr.op == "/" and isinstance(expr.right, Num) and expr.right.value == 0:
                        fail("division by zero", expr.line, expr.column, "Use a non-zero divisor or guard the division at runtime.")
                    return "int"
                if expr.op in ("==", "!="):
                    if left_type != right_type:
                        fail("equality operands must have matching types", expr.line, expr.column)
                    return "bool"
                if left_type != "int" or right_type != "int":
                    fail(f"operator '{expr.op}' requires int operands", expr.line, expr.column)
                return "bool"
            raise TypeError(f"unhandled expression node: {type(expr).__name__}")

        def body(statements, return_type):
            returns = False
            for statement in statements:
                if isinstance(statement, Let):
                    actual_type = expression(statement.expr)
                    declared_type = statement.type_name or actual_type
                    if declared_type not in ("int", "bool") or declared_type != actual_type:
                        fail(f"cannot initialize {declared_type} variable with {actual_type} value", statement.line, statement.column)
                    if statement.name in scopes[-1]:
                        fail(f"variable '{statement.name}' is already declared in this scope", statement.line, statement.column)
                    internal = statement.name
                    if len(scopes) > 1:
                        counter[0] += 1
                        internal = f"{internal}_{counter[0]}"
                    scopes[-1][statement.name] = (internal, declared_type)
                    statement.name = internal
                    info.locals.add(internal)
                    analysis.types[(function.name, internal)] = declared_type
                elif isinstance(statement, Assign):
                    internal, target_type = resolve(statement.name, statement.line, statement.column)
                    value_type = expression(statement.expr)
                    if target_type != value_type:
                        fail(f"cannot assign {value_type} value to {target_type} variable '{statement.name}'", statement.line, statement.column)
                    statement.name = internal
                elif isinstance(statement, Print):
                    value_type = expression(statement.expr)
                    if value_type == "void":
                        fail("cannot print a void value", statement.line)
                elif isinstance(statement, ExprStmt):
                    result_type = expression(statement.expr)
                    if not isinstance(statement.expr, Call) or result_type != "void":
                        fail("only void function calls can be used as statements", statement.line)
                elif isinstance(statement, Return):
                    if return_type == "void":
                        if statement.expr is not None:
                            fail("void function cannot return a value", statement.line)
                    elif statement.expr is None:
                        fail(f"function must return a {return_type} value", statement.line)
                    else:
                        actual = expression(statement.expr)
                        if actual != return_type:
                            fail(f"return type mismatch: expected {return_type}, got {actual}", statement.line)
                    returns = True
                elif isinstance(statement, If):
                    condition_type = expression(statement.cond)
                    if condition_type not in ("bool", "int"):
                        fail("if condition must be bool or int", statement.line)
                    scopes.append({})
                    then_returns = body(statement.then_body, return_type)
                    scopes.pop()
                    else_returns = False
                    if statement.else_body is not None:
                        scopes.append({})
                        else_returns = body(statement.else_body, return_type)
                        scopes.pop()
                    returns = returns or (then_returns and else_returns)
                elif isinstance(statement, While):
                    condition_type = expression(statement.cond)
                    if condition_type not in ("bool", "int"):
                        fail("while condition must be bool or int", statement.line)
                    scopes.append({})
                    body(statement.body, return_type)
                    scopes.pop()
            return returns

        result = body(function.body, function.return_type)
        if function.return_type != "void" and not result:
            fail(f"function '{function.name}' does not return on every path", function.line, function.column)

    for node in program.body:
        if isinstance(node, Function):
            check_function(node)

    scopes = [{}]
    global_counter = [0]

    def global_expression(expr):
        if isinstance(expr, (Num, Bool, Input)):
            return "int" if not isinstance(expr, Bool) else "bool"
        if isinstance(expr, Var):
            for scope in reversed(scopes):
                if expr.name in scope:
                    expr.name, var_type = scope[expr.name]
                    return var_type
            fail(f"variable '{expr.name}' used before declaration", expr.line, expr.column)
        if isinstance(expr, Neg):
            if global_expression(expr.operand) != "int":
                fail("unary '-' requires an int value", expr.line, expr.column)
            return "int"
        if isinstance(expr, Call):
            signature = signatures.get(expr.name)
            if signature is None:
                fail(f"unknown function '{expr.name}'", expr.line, expr.column)
            args, result = signature
            if len(args) != len(expr.arguments):
                fail(f"function '{expr.name}' expects {len(args)} argument(s), got {len(expr.arguments)}", expr.line, expr.column)
            for argument, expected in zip(expr.arguments, args):
                actual = global_expression(argument)
                if expected != actual:
                    fail(f"argument type mismatch for '{expr.name}': expected {expected}, got {actual}", expr.line, expr.column)
            return result
        if isinstance(expr, BinOp):
            left, right = global_expression(expr.left), global_expression(expr.right)
            if expr.op in ("+", "-", "*", "/"):
                if left != "int" or right != "int":
                    fail(f"operator '{expr.op}' requires int operands", expr.line, expr.column)
                if expr.op == "/" and isinstance(expr.right, Num) and expr.right.value == 0:
                    fail("division by zero", expr.line, expr.column)
                return "int"
            if expr.op in ("==", "!="):
                if left != right:
                    fail("equality operands must have matching types", expr.line, expr.column)
                return "bool"
            if left != "int" or right != "int":
                fail(f"operator '{expr.op}' requires int operands", expr.line, expr.column)
            return "bool"
        raise TypeError(f"unhandled expression node: {type(expr).__name__}")

    def global_body(statements):
        for statement in statements:
            if isinstance(statement, Function):
                continue
            if isinstance(statement, Let):
                actual = global_expression(statement.expr)
                declared_type = statement.type_name or actual
                if declared_type != actual or declared_type not in ("int", "bool"):
                    fail(f"cannot initialize {declared_type} variable with {actual} value", statement.line, statement.column)
                if statement.name in scopes[-1]:
                    fail(f"variable '{statement.name}' is already declared in this scope", statement.line, statement.column)
                if len(scopes) == 1 and statement.name in signatures:
                    fail(f"variable '{statement.name}' conflicts with a function name", statement.line, statement.column)
                internal = statement.name
                if len(scopes) > 1:
                    global_counter[0] += 1
                    internal += f"_{global_counter[0]}"
                scopes[-1][statement.name] = (internal, declared_type)
                statement.name = internal
                analysis.globals.add(internal)
                analysis.types[("<main>", internal)] = declared_type
            elif isinstance(statement, Assign):
                internal, expected = next((scope[statement.name] for scope in reversed(scopes) if statement.name in scope), (None, None))
                if internal is None:
                    fail(f"assignment to undeclared variable '{statement.name}'", statement.line, statement.column)
                actual = global_expression(statement.expr)
                if actual != expected:
                    fail(f"cannot assign {actual} value to {expected} variable '{statement.name}'", statement.line, statement.column)
                statement.name = internal
            elif isinstance(statement, Print):
                value_type = global_expression(statement.expr)
                if value_type == "void":
                    fail("cannot print a void value", statement.line)
            elif isinstance(statement, ExprStmt):
                result_type = global_expression(statement.expr)
                if not isinstance(statement.expr, Call) or result_type != "void":
                    fail("only void function calls can be used as statements", statement.line)
            elif isinstance(statement, If):
                condition_type = global_expression(statement.cond)
                if condition_type not in ("bool", "int"):
                    fail("if condition must be bool or int", statement.line)
                for branch in (statement.then_body, statement.else_body or []):
                    scopes.append({})
                    global_body(branch)
                    scopes.pop()
            elif isinstance(statement, While):
                condition_type = global_expression(statement.cond)
                if condition_type not in ("bool", "int"):
                    fail("while condition must be bool or int", statement.line)
                scopes.append({})
                global_body(statement.body)
                scopes.pop()
            elif isinstance(statement, Return):
                fail("return is only valid inside a function", statement.line)

    global_body(program.body)
    analysis.globals = analysis.globals
    return analysis
