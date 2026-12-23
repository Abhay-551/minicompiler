from .lexer import tokenize
from .parser import Parser
from .checker import check
from .codegen_python import generate_python
from .codegen_c import generate_c
from .codegen_cpp import generate_cpp
from .codegen_java import generate_java
from .codegen_javascript import generate_javascript
from .codegen_typescript import generate_typescript
from .codegen_php import generate_php
from .errors import CompileError
from .optimizer import optimize


CODEGENS = {
    "python": lambda program, declared: generate_python(program),
    "c": lambda program, declared: generate_c(program, declared),
    "cpp": lambda program, declared: generate_cpp(program, declared),
    "java": lambda program, declared: generate_java(program, declared),
    "javascript": lambda program, declared: generate_javascript(program),
    "typescript": lambda program, declared: generate_typescript(program),
    "php": lambda program, declared: generate_php(program),
}

SUPPORTED_TARGETS = tuple(CODEGENS)


def compile_source(source, target="python", filename="<input>"):
    """Full pipeline: source text -> target code (string)."""
    target = target.lower()
    if target not in CODEGENS:
        raise CompileError(
            f"Unsupported target '{target}'. Choose from: {', '.join(SUPPORTED_TARGETS)}"
        )
    tokens = tokenize(source, filename=filename)
    program = Parser(tokens, filename=filename).parse()
    declared = check(program, filename=filename)
    program = optimize(program)
    return CODEGENS[target](program, declared)
