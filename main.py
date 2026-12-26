"""Command-line driver for the mini compiler.

Examples:
    python main.py examples/hello.mini                  # show generated Python
    python main.py examples/hello.mini --target c       # show generated C
    python main.py examples/hello.mini --run            # compile to Python and run
    python main.py examples/hello.mini --target c --run # compile with gcc and run
    python main.py examples/hello.mini -o out.py        # write output to a file
    python main.py examples/hello.mini --tokens         # show lexer output
    python main.py examples/hello.mini --ast            # show parse tree
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pprint import pprint

from compiler import compile_source, compile_ir, CompileError
from compiler.lexer import tokenize
from compiler.parser import Parser


def run_python(code):
    exec(compile(code, "<generated>", "exec"), {})


def run_c(code):
    cc = shutil.which("gcc") or shutil.which("cc") or shutil.which("clang")
    if cc is None:
        print("No C compiler found (install gcc or clang). Showing C code instead:\n")
        print(code)
        return
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "out.c")
        exe = os.path.join(tmp, "out.exe" if os.name == "nt" else "out")
        with open(src, "w") as f:
            f.write(code)
        result = subprocess.run([cc, src, "-o", exe], capture_output=True, text=True)
        if result.returncode != 0:
            print("C compilation failed:\n" + result.stderr)
            sys.exit(1)
        subprocess.run([exe])


def run_cpp(code):
    compiler = shutil.which("g++") or shutil.which("clang++") or shutil.which("c++")
    if compiler is None:
        print("No C++ compiler found (install g++ or clang++). Showing C++ code instead:\n")
        print(code)
        return
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "out.cpp")
        exe = os.path.join(tmp, "out.exe" if os.name == "nt" else "out")
        with open(src, "w", encoding="utf-8") as f:
            f.write(code)
        result = subprocess.run([compiler, src, "-o", exe], capture_output=True, text=True)
        if result.returncode != 0:
            print("C++ compilation failed:\n" + result.stderr)
            sys.exit(1)
        subprocess.run([exe])


def run_java(code):
    javac = shutil.which("javac")
    java = shutil.which("java")
    if javac is None or java is None:
        print("No Java toolchain found (install JDK). Showing Java code instead:\n")
        print(code)
        return
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "Main.java")
        with open(src, "w", encoding="utf-8") as f:
            f.write(code)
        result = subprocess.run([javac, src], cwd=tmp, capture_output=True, text=True)
        if result.returncode != 0:
            print("Java compilation failed:\n" + result.stderr)
            sys.exit(1)
        subprocess.run([java, "-cp", tmp, "Main"])


def run_external(code, target):
    if target == "javascript":
        command = shutil.which("node")
        suffix = ".js"
        missing = "No Node.js runtime found"
    elif target == "typescript":
        tsx = shutil.which("tsx")
        if tsx:
            command = tsx
            suffix = ".ts"
            missing = None
        else:
            tsc = shutil.which("tsc")
            node = shutil.which("node")
            if tsc is None or node is None:
                print("No TypeScript toolchain found (install tsc and Node.js). Showing TypeScript code instead:\n")
                print(code)
                return
            with tempfile.TemporaryDirectory() as tmp:
                src = os.path.join(tmp, "out.ts")
                js = os.path.join(tmp, "out.js")
                with open(src, "w", encoding="utf-8") as f:
                    f.write(code)
                result = subprocess.run([tsc, "--target", "ES2020", "--module", "commonjs", "--esModuleInterop", "--skipLibCheck", src, "--outDir", tmp], capture_output=True, text=True)
                if result.returncode != 0:
                    print("TypeScript compilation failed:\n" + result.stderr)
                    sys.exit(1)
                subprocess.run([node, js])
            return
    else:
        command = shutil.which("php")
        suffix = ".php"
        missing = "No PHP runtime found"

    if command is None:
        print(f"{missing}. Showing {target} code instead:\n")
        print(code)
        return
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "out" + suffix)
        with open(src, "w", encoding="utf-8") as f:
            f.write(code)
        subprocess.run([command, src])


def interactive_session(target):
    print("Mini compiler interactive mode")
    print("Enter one complete mini program. Submit a blank line to compile and run.")
    print("Press Ctrl+Z then Enter to exit on Windows.")

    while True:
        lines = []
        try:
            while True:
                line = input("mini> ")
                if not line:
                    break
                lines.append(line)
        except EOFError:
            print()
            break

        if not lines:
            continue

        source = "\n".join(lines)
        try:
            code = compile_source(source, target, filename="<interactive>")
            if target == "c":
                run_c(code)
            elif target == "cpp":
                run_cpp(code)
            elif target == "java":
                run_java(code)
            elif target in ("javascript", "typescript", "php"):
                run_external(code, target)
            else:
                run_python(code)
        except CompileError as e:
            print(f"Compile error: {e}")


def main():
    ap = argparse.ArgumentParser(description="Mini language multi-target transpiler")
    ap.add_argument("file", nargs="?", help="source file (.mini); omit or use - to read source from stdin")
    ap.add_argument("--target", choices=["python", "c", "cpp", "java", "javascript", "typescript", "php"], default="python")
    ap.add_argument("--run", action="store_true", help="compile and run the program")
    ap.add_argument("-i", "--interactive", action="store_true", help="open the interactive terminal compiler")
    ap.add_argument("-o", "--output", help="write generated code to this file")
    ap.add_argument("--tokens", action="store_true", help="print lexer output and stop")
    ap.add_argument("--ast", action="store_true", help="print the AST and stop")
    ap.add_argument("--ir", action="store_true", help="print typed intermediate representation and stop")
    ap.add_argument("--check", action="store_true", help="check the source and report recoverable syntax errors")
    args = ap.parse_args()

    if args.interactive:
        interactive_session(args.target)
        return

    if args.file is None:
        if sys.stdin.isatty():
            interactive_session(args.target)
            return
        source = sys.stdin.read()
    elif args.file == "-":
        source = sys.stdin.read()
    else:
        try:
            with open(args.file, encoding="utf-8") as f:
                source = f.read()
        except OSError as e:
            print(f"Cannot open file: {e}")
            sys.exit(1)

    try:
        if args.tokens:
            for tok in tokenize(source, filename=args.file or "<input>"):
                print(tok)
            return
        if args.ast:
            pprint(Parser(tokenize(source, filename=args.file or "<input>"), filename=args.file or "<input>").parse())
            return
        if args.check:
            parser = Parser(tokenize(source, filename=args.file or "<input>"), filename=args.file or "<stdin>")
            parser.parse(recover_errors=True)
            if parser.diagnostics:
                for diagnostic in parser.diagnostics:
                    print(diagnostic.attach_source(source))
                sys.exit(1)
            compile_ir(source, filename=args.file or "<stdin>")
            print("No errors found.")
            return
        if args.ir:
            pprint(compile_ir(source, filename=args.file or "<stdin>"))
            return

        code = compile_source(source, args.target, filename=args.file or "<stdin>")

        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(code)
            print(f"Wrote {args.output}")
        if args.run:
            if args.target == "c":
                run_c(code)
            elif args.target == "cpp":
                run_cpp(code)
            elif args.target == "java":
                run_java(code)
            elif args.target in ("javascript", "typescript", "php"):
                run_external(code, args.target)
            else:
                run_python(code)
        elif not args.output:
            print(code)
    except CompileError as e:
        print(f"Compile error: {e.attach_source(source)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
