# Mini Compiler: mini language -> multiple targets

A small compiler (transpiler) written in pure Python. No external libraries.

## Requirements
- Python 3.8 or newer
- (Optional) target runtimes/compilers for `--run`

## Quick start
    python main.py examples/loop.mini --run
    python main.py --interactive
    python main.py                 # interactive when launched in a terminal
    echo "let x = 5; print x * 2;" | python main.py --run
    python main.py examples/input.mini --run

## Web playground
    python web.py

Open http://127.0.0.1:8080. The playground uses no external Python or
JavaScript dependencies and can compile Mini source to every supported target.

## Commands
    python main.py FILE                     show generated Python
    python main.py FILE --target c          show generated C
    python main.py FILE --target cpp         show generated C++
    python main.py FILE --target java        show generated Java
    python main.py FILE --target javascript  show generated JavaScript
    python main.py FILE --target typescript  show generated TypeScript
    python main.py FILE --target php         show generated PHP
    python main.py FILE --run               compile to Python and run
    python main.py FILE --target c --run    compile to C with gcc and run
    python main.py FILE -o out.py           save generated code
    python main.py FILE --tokens            show lexer output
    python main.py FILE --ast               show the parse tree
    python main.py FILE --ir                show typed intermediate representation
    python main.py FILE --check             check source and recover from syntax errors

## Run the tests
    python -m unittest discover tests -v

## The language
    let x = 5;                    declare and infer an int variable
    let x = input();               read an integer from live stdin
    x = x + 1;                    assign
    print x * 2;                  print an integer
    let enabled: bool = true;
    if (x > 3) { ... } else { ... }
    while (x > 0) { ... }
    // comment

Typed functions and booleans:
    fn factorial(n: int) -> int {
      if (n <= 1) { return 1; }
      else { return n * factorial(n - 1); }
    }
    fn is_ready(value: bool) -> bool { return value; }
    let result: int = factorial(5);
    print result;

Types: int, bool, void (function return types). Boolean values are represented as 1/0.
Operators: + - * / (integer division), == != < > <= >=, unary -

## Modern compiler features
- Source diagnostics include filenames, line numbers, columns, and hints.
- Lexical and semantic scopes support nested block shadowing.
- Dynamic division by zero is guarded in every generated target.
- Constant folding and compile-time removal of unreachable `if`/`while` branches.
- Generated code uses unique internal names for shadowed variables.
- Typed functions support parameters, return values, mutual calls, and recursion.
- `--check` reports recoverable syntax errors with source excerpts and carets.
- `--ir` displays the typed backend-neutral representation.
- The web playground has syntax highlighting and Code/Tokens/AST/IR tabs.

## Development
    python -m pip install -e ".[dev]"
    ruff check compiler tests main.py web.py
    mypy compiler
    python -m unittest discover tests -v

## Project layout
    main.py                  command-line driver
    compiler/lexer.py        phase 1: text -> tokens
    compiler/parser.py       phase 2: tokens -> AST (grammar in docstring)
    compiler/ast_nodes.py    source AST node classes
    compiler/checker.py      name and type analysis
    compiler/ir.py           typed backend-neutral IR
    compiler/codegen_python.py  phase 4a: AST -> Python
    compiler/codegen_c.py       phase 4b: AST -> C
    compiler/codegen_cpp.py     phase 4c: AST -> C++
    compiler/codegen_java.py    phase 4d: AST -> Java
    compiler/codegen_javascript.py
    compiler/codegen_typescript.py
    compiler/codegen_php.py
    examples/                sample programs (and error cases)
    tests/test_compiler.py   unit tests
