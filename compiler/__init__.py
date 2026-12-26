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
from .ir import lower_to_ir


CODEGENS = {
    "python": generate_python,
    "c": generate_c,
    "cpp": generate_cpp,
    "java": generate_java,
    "javascript": generate_javascript,
    "typescript": generate_typescript,
    "php": generate_php,
}

SUPPORTED_TARGETS = tuple(CODEGENS)


def compile_ir(source, filename="<input>"):
    """Parse, type-check, optimize, and lower source into typed IR."""
    try:
        tokens = tokenize(source, filename=filename)
        program = Parser(tokens, filename=filename).parse()
        analysis = check(program, filename=filename)
        program = optimize(program)
        return lower_to_ir(program, analysis)
    except CompileError as error:
        raise error.attach_source(source)


def compile_source(source, target="python", filename="<input>"):
    """Compile source into code for one of the supported target languages."""
    target = target.lower()
    if target not in CODEGENS:
        raise CompileError(
            f"Unsupported target '{target}'. Choose from: {', '.join(SUPPORTED_TARGETS)}"
        )
    ir_program = compile_ir(source, filename=filename)
    return CODEGENS[target](ir_program)
