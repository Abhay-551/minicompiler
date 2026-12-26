"""Run with:  python -m unittest discover tests -v"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from compiler import compile_source, CompileError
from compiler.lexer import tokenize
from compiler.parser import Parser
from compiler import compile_ir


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

    def test_recursive_typed_functions_and_booleans(self):
        source = """
fn factorial(n: int) -> int {
  if (n <= 1) { return 1; }
  else { return n * factorial(n - 1); }
}
fn is_even(n: int) -> bool {
  if (n == 0) { return true; }
  else { return is_odd(n - 1); }
}
fn is_odd(n: int) -> bool {
  if (n == 0) { return false; }
  else { return is_even(n - 1); }
}
let answer: int = factorial(5);
let flag: bool = is_even(answer);
print answer;
print flag;
"""
        self.assertEqual(run(source), ["120", "1"])

    def test_functions_are_emitted_for_each_backend(self):
        source = "fn identity(x: int) -> int { return x; } print identity(3);"
        for target in ("python", "c", "cpp", "java", "javascript", "typescript", "php"):
            with self.subTest(target=target):
                generated = compile_source(source, target)
                self.assertIn("identity", generated)

    def test_type_errors_for_function_calls(self):
        with self.assertRaisesRegex(CompileError, "argument type mismatch"):
            compile_source("fn f(x: bool) -> int { return 1; } print f(3);")

    def test_typed_ir_has_function_and_symbol_types(self):
        ir = compile_ir("fn inc(x: int) -> int { return x + 1; } let y: int = inc(2);")
        self.assertEqual([function.name for function in ir.functions], ["inc"])
        self.assertEqual(ir.types[("inc", "x")], "int")
        self.assertIn("y", ir.globals)

    def test_parser_recovers_multiple_syntax_errors(self):
        parser = Parser(tokenize("let a = ;\nlet b = ;\nprint 3;"))
        parser.parse(recover_errors=True)
        self.assertEqual(len(parser.diagnostics), 2)

    def test_diagnostics_include_source_excerpt(self):
        with self.assertRaises(CompileError) as error:
            compile_source("let x = 1;\nprint missing;", filename="sample.mini")
        self.assertIn("sample.mini:2:", str(error.exception))
        self.assertIn("print missing;", str(error.exception))
        self.assertIn("^", str(error.exception))

    def test_generated_c_recursive_function_runs(self):
        compiler = shutil.which("gcc") or shutil.which("clang")
        if compiler is None:
            self.skipTest("C compiler is not installed")
        source = "fn fact(n: int) -> int { if (n <= 1) { return 1; } else { return n * fact(n - 1); } } print fact(5);"
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = os.path.join(temp_dir, "program.c")
            executable_path = os.path.join(temp_dir, "program.exe" if os.name == "nt" else "program")
            with open(source_path, "w", encoding="utf-8") as file:
                file.write(compile_source(source, "c"))
            compiled = subprocess.run([compiler, source_path, "-o", executable_path], capture_output=True, text=True)
            self.assertEqual(compiled.returncode, 0, compiled.stderr)
            result = subprocess.run([executable_path], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "120")

    def test_generated_javascript_recursive_function_runs(self):
        node = shutil.which("node")
        if node is None:
            self.skipTest("Node.js is not installed")
        source = "fn fact(n: int) -> int { if (n <= 1) { return 1; } else { return n * fact(n - 1); } } print fact(5);"
        with tempfile.TemporaryDirectory() as temp_dir:
            source_path = os.path.join(temp_dir, "program.js")
            with open(source_path, "w", encoding="utf-8") as file:
                file.write(compile_source(source, "javascript"))
            result = subprocess.run([node, source_path], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "120")

    def test_void_function_statement_call(self):
        self.assertEqual(run("fn show() -> void { print 7; return; } show();"), ["7"])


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
        self.assertIn("declare const require:", code)
        self.assertIn('const fs = require("fs");', code)
        self.assertIn("let x: number", code)

    def test_php_output_shape(self):
        code = compile_source("let x = 1; print x;", "php")
        self.assertIn("<?php", code)
        self.assertIn("$x = 1;", code)
        self.assertIn("echo $x", code)

    def test_unknown_target(self):
        with self.assertRaises(CompileError):
            compile_source("print 1;", "unknown")


class BackendIntegrationTests(unittest.TestCase):
    source = (
        "fn fact(n: int) -> int { if (n <= 1) { return 1; } "
        "else { return n * fact(n - 1); } } "
        "fn truth() -> bool { return true; } "
        "print fact(5); print truth();"
    )

    def test_available_generated_backends_execute(self):
        ran = []
        targets = {
            "c": [shutil.which("gcc"), shutil.which("clang")],
            "cpp": [shutil.which("g++"), shutil.which("clang++"), shutil.which("c++")],
            "java": [shutil.which("javac"), shutil.which("java")],
            "javascript": [shutil.which("node")],
            "typescript": [shutil.which("tsx"), shutil.which("tsc"), shutil.which("node")],
            "php": [shutil.which("php")],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            for target, tools in targets.items():
                if target == "java" and not all(tools):
                    continue
                if target == "typescript" and not tools[0] and not all(tools[1:]):
                    continue
                if target not in ("java", "typescript") and not any(tools):
                    continue
                ran.append(target)
                extension = {
                    "c": ".c", "cpp": ".cpp", "java": ".java",
                    "javascript": ".js", "typescript": ".ts", "php": ".php",
                }[target]
                stem = "Main" if target == "java" else "program"
                source_path = os.path.join(temp_dir, stem + extension)
                with open(source_path, "w", encoding="utf-8") as file:
                    file.write(compile_source(self.source, target))

                if target == "c":
                    executable = os.path.join(temp_dir, "program.exe" if os.name == "nt" else "program")
                    built = subprocess.run([next(tool for tool in tools if tool), source_path, "-o", executable], capture_output=True, text=True)
                    self.assertEqual(built.returncode, 0, built.stderr)
                    command = [executable]
                elif target == "cpp":
                    executable = os.path.join(temp_dir, "program.exe" if os.name == "nt" else "program")
                    built = subprocess.run([next(tool for tool in tools if tool), source_path, "-o", executable], capture_output=True, text=True)
                    self.assertEqual(built.returncode, 0, built.stderr)
                    command = [executable]
                elif target == "java":
                    built = subprocess.run([tools[0], source_path], cwd=temp_dir, capture_output=True, text=True)
                    self.assertEqual(built.returncode, 0, built.stderr)
                    command = [tools[1], "-cp", temp_dir, "Main"]
                elif target == "javascript":
                    command = [tools[0], source_path]
                elif target == "typescript" and tools[0]:
                    command = [tools[0], source_path]
                elif target == "typescript":
                    built = subprocess.run(
                        [tools[1], "--target", "ES2020", "--module", "commonjs", "--skipLibCheck", source_path, "--outDir", temp_dir],
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(built.returncode, 0, built.stderr)
                    command = [tools[2], os.path.join(temp_dir, "program.js")]
                else:
                    command = [tools[0], source_path]

                result = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, f"{target}: {result.stderr}")
                self.assertEqual(result.stdout.strip().splitlines(), ["120", "1"], target)
        if not ran:
            self.skipTest("No optional target toolchain is installed")


if __name__ == "__main__":
    unittest.main()
