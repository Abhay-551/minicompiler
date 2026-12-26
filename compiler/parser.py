"""Phase 2 - Parser: tokens -> AST (recursive descent).

Grammar (BNF):
    program ::= (function | stmt)*
    function ::= "fn" ID "(" [ ID ":" type { "," ID ":" type } ] ")" "->" type block
    type    ::= "int" | "bool" | "void"
    stmt    ::= "let" ID "=" expr ";"
              | ID "=" expr ";"
              | "print" expr ";"
              | "if" "(" expr ")" block [ "else" block ]
              | "while" "(" expr ")" block
              | "return" [ expr ] ";"
              | ID "(" [ expr { "," expr } ] ")" ";"
    block   ::= "{" stmt* "}"
    expr    ::= arith [ ("=="|"!="|"<"|">"|"<="|">=") arith ]
    arith   ::= term  { ("+"|"-") term }
    term    ::= factor { ("*"|"/") factor }
    factor  ::= NUM | "true" | "false" | ID [ "(" [ expr { "," expr } ] ")" ]
              | "input" "(" ")" | "(" expr ")" | "-" factor
"""
from .errors import CompileError
from .ast_nodes import (
    Num, Bool, Var, Neg, Input, Call, BinOp, Let, Assign, Print,
    If, While, Return, ExprStmt, Parameter, Function, Program,
)

COMPARE_OPS = ("==", "!=", "<", ">", "<=", ">=")


class Parser:
    def __init__(self, tokens, filename="<input>"):
        self.tokens = tokens
        self.pos = 0
        self.filename = filename
        self.diagnostics = []
        self.recover_errors = False

    # ---- helpers
    def peek(self):
        return self.tokens[self.pos][0]

    def line(self):
        return self.tokens[self.pos][2]

    def column(self):
        return self.tokens[self.pos][3]

    def eat(self, kind):
        k, text, line, column = self.tokens[self.pos]
        if k != kind:
            found = "end of file" if k == "EOF" else repr(text)
            raise CompileError(
                f"expected {kind!r} but found {found}",
                filename=self.filename,
                line=line,
                column=column,
                hint=f"Insert {kind!r} at this position.",
            )
        self.pos += 1
        return text

    # ---- grammar rules
    def parse(self, recover_errors=False):
        self.recover_errors = recover_errors
        body = []
        while self.peek() != "EOF":
            try:
                if self.peek() == "fn":
                    body.append(self.function())
                else:
                    body.append(self.statement())
            except CompileError as error:
                if not self.recover_errors:
                    raise
                self.diagnostics.append(error)
                self.synchronize()
        return Program(body)

    def synchronize(self, stop_at_brace=False):
        start = self.pos
        while self.peek() != "EOF":
            if self.peek() == ";":
                self.pos += 1
                return
            if self.peek() == "}":
                if not stop_at_brace:
                    self.pos += 1
                return
            if self.peek() == "fn" and self.pos > start:
                return
            self.pos += 1
        if self.pos == start and self.peek() != "EOF":
            self.pos += 1

    def type_name(self):
        kind = self.peek()
        if kind not in ("int", "bool", "void"):
            self.eat("int")
        return self.eat(kind)

    def function(self):
        line = self.line()
        self.eat("fn")
        column = self.column()
        name = self.eat("ID")
        self.eat("(")
        parameters = []
        if self.peek() != ")":
            while True:
                parameter_line = self.line()
                parameter_column = self.column()
                parameter_name = self.eat("ID")
                self.eat(":")
                parameters.append(Parameter(parameter_name, self.type_name(), parameter_line, parameter_column))
                if self.peek() != ",":
                    break
                self.eat(",")
        self.eat(")")
        self.eat("-")
        self.eat(">")
        return_type = self.type_name()
        body = self.block()
        return Function(name, parameters, return_type, body, line, column)

    def block(self):
        self.eat("{")
        body = []
        while self.peek() not in ("}", "EOF"):
            try:
                body.append(self.statement())
            except CompileError as error:
                if not self.recover_errors:
                    raise
                self.diagnostics.append(error)
                self.synchronize(stop_at_brace=True)
        self.eat("}")
        return body

    def statement(self):
        kind, line = self.peek(), self.line()

        if kind == "let":
            self.eat("let")
            name_column = self.column()
            name = self.eat("ID")
            type_name = None
            if self.peek() == ":":
                self.eat(":")
                type_name = self.type_name()
            self.eat("=")
            expr = self.expression()
            self.eat(";")
            return Let(name, expr, line, name_column, type_name)

        if kind == "ID":
            if self.tokens[self.pos + 1][0] == "(":
                expression = self.expression()
                self.eat(";")
                return ExprStmt(expression, line)
            name_column = self.column()
            name = self.eat("ID")
            self.eat("=")
            expr = self.expression()
            self.eat(";")
            return Assign(name, expr, line, name_column)

        if kind == "print":
            self.eat("print")
            expr = self.expression()
            self.eat(";")
            return Print(expr, line)

        if kind == "if":
            self.eat("if")
            self.eat("(")
            cond = self.expression()
            self.eat(")")
            then_body = self.block()
            else_body = None
            if self.peek() == "else":
                self.eat("else")
                else_body = self.block()
            return If(cond, then_body, else_body, line)

        if kind == "while":
            self.eat("while")
            self.eat("(")
            cond = self.expression()
            self.eat(")")
            return While(cond, self.block(), line)

        if kind == "return":
            self.eat("return")
            expr = None if self.peek() == ";" else self.expression()
            self.eat(";")
            return Return(expr, line)

        found = "end of file" if kind == "EOF" else repr(self.tokens[self.pos][1])
        raise CompileError(
            f"unexpected {found}, expected a statement",
            filename=self.filename,
            line=line,
            column=self.column(),
        )

    def expression(self):
        left = self.arith()
        if self.peek() in COMPARE_OPS:
            line = self.line()
            column = self.column()
            op = self.eat(self.peek())
            left = BinOp(op, left, self.arith(), line, column)
        return left

    def arith(self):
        left = self.term()
        while self.peek() in ("+", "-"):
            line = self.line()
            column = self.column()
            op = self.eat(self.peek())
            left = BinOp(op, left, self.term(), line, column)
        return left

    def term(self):
        left = self.factor()
        while self.peek() in ("*", "/"):
            line = self.line()
            column = self.column()
            op = self.eat(self.peek())
            left = BinOp(op, left, self.factor(), line, column)
        return left

    def factor(self):
        kind, line = self.peek(), self.line()
        if kind == "NUM":
            return Num(int(self.eat("NUM")))
        if kind in ("true", "false"):
            return Bool(self.eat(kind) == "true")
        if kind == "ID":
            token_column = self.column()
            name = self.eat("ID")
            if self.peek() == "(":
                self.eat("(")
                arguments = []
                if self.peek() != ")":
                    while True:
                        arguments.append(self.expression())
                        if self.peek() != ",":
                            break
                        self.eat(",")
                self.eat(")")
                return Call(name, arguments, line, token_column)
            return Var(name, line, token_column)
        if kind == "(":
            self.eat("(")
            expr = self.expression()
            self.eat(")")
            return expr
        if kind == "input":
            self.eat("input")
            self.eat("(")
            self.eat(")")
            return Input(line)
        if kind == "-":
            column = self.column()
            self.eat("-")
            return Neg(self.factor(), line, column)
        found = "end of file" if kind == "EOF" else repr(self.tokens[self.pos][1])
        raise CompileError(
            f"expected an expression but found {found}",
            filename=self.filename,
            line=line,
            column=self.column(),
        )
