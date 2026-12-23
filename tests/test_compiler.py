"""Run with:  python -m unittest discover tests -v"""
import contextlib
import io
import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from compiler import compile_source, CompileError
from compiler.lexer import tokenize


def run(src):
    """Compile to Python, execute, and return what was printed."""
    code = compile_source(src, "python")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile(code, "<test>", "exec"), {})
    return buf.getvalue().split()


class LexerTests(unittest.TestCase):
    def kinds(self, src):
        return [t[0] for t in tokenize(src)]

    def test_let(self):
        self.assertEqual(self.kinds("let x = 5;"), ["let", "ID", "=", "NUM", ";", "EOF"])

    def test_two_char_operator(self):
        self.assertEqual(self.kinds("x<=10"), ["ID", "<=", "NUM", "EOF"])

    def test_keyword_prefix_is_identifier(self):
        self.assertEqual(self.kinds("letter = 1;")[0], "ID")

    def test_comment_and_line_numbers(self):
        toks = tokenize("// hi\nx")
        self.assertEqual(toks[0][:3], ("ID", "x", 2))

    def test_bad_character(self):
        with self.assertRaises(CompileError):
            tokenize("x = 3 @ 4;")


class ProgramTests(unittest.TestCase):
    def test_precedence(self):
        self.assertEqual(run("print 2 + 3 * 4;"), ["14"])

    def test_parentheses(self):
        self.assertEqual(run("print (2 + 3) * 4;"), ["20"])

    def test_unary_minus(self):
        self.assertEqual(run("print -5 + 2;"), ["-3"])

    def test_live_input(self):
        code = compile_source("let x = input(); print x * 2;", "python")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), patch("sys.stdin", io.StringIO("21\n")):
            exec(compile(code, "<test>", "exec"), {})
        self.assertEqual(buf.getvalue().split(), ["42"])

    def test_c_style_division(self):
        self.assertEqual(run("print -7 / 2;"), ["-3"])

    def test_runtime_division_by_zero(self):
        code = compile_source("let x = 0; print 10 / x;", "python")
        with self.assertRaises(ZeroDivisionError):
            exec(compile(code, "<test>", "exec"), {})

    def test_comparison_prints_1_or_0(self):
        self.assertEqual(run("print 3 < 5; print 5 < 3;"), ["1", "0"])

    def test_while(self):
        self.assertEqual(run("let i = 0; while (i < 3) { print i; i = i + 1; }"), ["0", "1", "2"])

    def test_if_else(self):
        self.assertEqual(run("if (1 > 2) { print 1; } else { print 2; }"), ["2"])

    def test_empty_block(self):
        self.assertEqual(run("if (1 > 0) { }"), [])

    def test_factorial(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "examples", "factorial.mini"), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(run(src), ["720"])

    def test_fibonacci(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "examples", "fibonacci.mini"), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(run(src), "0 1 1 2 3 5 8 13 21 34".split())

    def test_primes(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "examples", "primes.mini"), encoding="utf-8") as f:
            src = f.read()
        self.assertEqual(run(src), "2 3 5 7 11 13 17 19 23 29".split())

    def test_block_scopes_allow_shadowing(self):
        src = "let x = 1; if (1 > 0) { let x = 2; print x; } print x;"
        self.assertEqual(run(src), ["2", "1"])

    def test_constant_folding(self):
        code = compile_source("print 2 + 3 * 4;", "python")
        self.assertIn("print(14)", code)

    def test_unreachable_if_elimination(self):
        code = compile_source("if (0) { print 1; } else { print 2; }", "python")
        self.assertNotIn("print(1)", code)
        self.assertIn("print(2)", code)


class ErrorTests(unittest.TestCase):
    def assertError(self, src, text):
        with self.assertRaises(CompileError) as cm:
            compile_source(src)
        self.assertIn(text, str(cm.exception))

    def test_undeclared(self):
        self.assertError("let a = 5;\nprint b;", "<input>:2:")

    def test_assign_undeclared(self):
        self.assertError("x = 1;", "undeclared")

    def test_redeclared(self):
        self.assertError("let a = 1; let a = 2;", "already declared")

    def test_missing_semicolon(self):
        self.assertError("let a = 5\nprint a;", "expected ';'")

    def test_missing_brace(self):
        self.assertError("while (1 > 0) { print 1;", "expected '}'")

    def test_division_by_zero(self):
        self.assertError("let a = 1 / 0;", "division by zero")


class CTargetTests(unittest.TestCase):
    def test_c_output_shape(self):
        code = compile_source("let x = 1; print x;", "c")
        self.assertIn("#include <stdio.h>", code)
        self.assertIn("int x;", code)
        self.assertIn('printf("%d\\n", x);', code)

    def test_c_input_output_shape(self):
        code = compile_source("let x = input(); print x;", "c")
        self.assertIn("static int _read_int(void)", code)
        self.assertIn("scanf(\"%d\", &value);", code)
        self.assertIn("_read_int()", code)


class AdditionalTargetTests(unittest.TestCase):
    def test_cpp_output_shape(self):
        code = compile_source("let x = 1; print x;", "cpp")
        self.assertIn("#include <iostream>", code)
        self.assertIn("int main()", code)

    def test_java_output_shape(self):
        code = compile_source("let x = 1; print x;", "java")
        self.assertIn("public class Main", code)
        self.assertIn("System.out.println(x);", code)

    def test_javascript_output_shape(self):
        code = compile_source("let x = 7 / 2; print x;", "javascript")
        self.assertIn("require(", code)
        self.assertIn("_div(", code)

    def test_typescript_output_shape(self):
        code = compile_source("let x = 1; print x;", "typescript")
        self.assertIn('import * as fs from "fs"', code)
        self.assertIn("let x: number", code)

    def test_php_output_shape(self):
        code = compile_source("let x = 1; print x;", "php")
        self.assertIn("<?php", code)
        self.assertIn("$x = 1;", code)
        self.assertIn("echo $x", code)

    def test_unknown_target(self):
        with self.assertRaises(CompileError):
            compile_source("print 1;", "unknown")


if __name__ == "__main__":
    unittest.main()
