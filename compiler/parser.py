"""Phase 2 - Parser: tokens -> AST (recursive descent).

Grammar (BNF):
    program ::= stmt*
    stmt    ::= "let" ID "=" expr ";"
              | ID "=" expr ";"
              | "print" expr ";"
              | "if" "(" expr ")" block [ "else" block ]
              | "while" "(" expr ")" block
    block   ::= "{" stmt* "}"
    expr    ::= arith [ ("=="|"!="|"<"|">"|"<="|">=") arith ]
    arith   ::= term  { ("+"|"-") term }
    term    ::= factor { ("*"|"/") factor }
    factor  ::= NUM | ID | "input" "(" ")" | "(" expr ")" | "-" factor
"""
from .errors import CompileError
from .ast_nodes import (Num, Var, Neg, Input, BinOp, Let, Assign, Print,
                        If, While, Program)

COMPARE_OPS = ("==", "!=", "<", ">", "<=", ">=")


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # ---- helpers
    def peek(self):
        return self.tokens[self.pos][0]
    33333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333333

    def line(self):
        return self.tokens[self.pos][2]

    def eat(self, kind):
        k, text, line = self.tokens[self.pos]
        if k != kind:
            found = "end of file" if k == "EOF" else repr(text)
            raise CompileError(f"Line {line}: expected {kind!r} but found {found}")
        self.pos += 1
        return text

    # ---- grammar rules
    def parse(self):
        body = []
        while self.peek() != "EOF":
            body.append(self.statement())
        return Program(body)

    def block(self):
        self.eat("{")
        body = []
        while self.peek() not in ("}", "EOF"):
            body.append(self.statement())
        self.eat("}")
        return body

    def statement(self):
        kind, line = self.peek(), self.line()

        if kind == "let":
            self.eat("let")
            name = self.eat("ID")
            self.eat("=")
            expr = self.expression()
            self.eat(";")
            return Let(name, expr, line)

        if kind == "ID":
            name = self.eat("ID")
            self.eat("=")
            expr = self.expression()
            self.eat(";")
            return Assign(name, expr, line)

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

        found = "end of file" if kind == "EOF" else repr(self.tokens[self.pos][1])
        raise CompileError(f"Line {line}: unexpected {found}, expected a statement")

    def expression(self):
        left = self.arith()
        if self.peek() in COMPARE_OPS:
            line = self.line()
            op = self.eat(self.peek())
            left = BinOp(op, left, self.arith(), line)
        return left

    def arith(self):
        left = self.term()
        while self.peek() in ("+", "-"):
            line = self.line()
            op = self.eat(self.peek())
            left = BinOp(op, left, self.term(), line)
        return left

    def term(self):
        left = self.factor()
        while self.peek() in ("*", "/"):
            line = self.line()
            op = self.eat(self.peek())
            left = BinOp(op, left, self.factor(), line)
        return left

    def factor(self):
        kind, line = self.peek(), self.line()
        if kind == "NUM":
            return Num(int(self.eat("NUM")))
        if kind == "ID":
            return Var(self.eat("ID"), line)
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
            self.eat("-")
            return Neg(self.factor())
        found = "end of file" if kind == "EOF" else repr(self.tokens[self.pos][1])
        raise CompileError(f"Line {line}: expected an expression but found {found}")
