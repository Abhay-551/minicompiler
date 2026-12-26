"""Phase 1 - Lexer: source text -> list of tokens.

A token is a tuple: (kind, text, line, column)
  - keywords, operators and punctuation use their own text as kind ("let", "+", ";")
  - other kinds: "ID", "NUM", "EOF"
"""
import re
from .errors import CompileError

KEYWORDS = {
    "let", "print", "if", "else", "while", "input",
    "fn", "return", "true", "false", "int", "bool", "void",
}

# Order matters: COMMENT before OP (so // is not two '/'),
# two-character operators before one-character ones, MISMATCH last.
TOKEN_SPEC = [
    ("COMMENT",  r"//[^\n]*"),
    ("NUM",      r"\d+"),
    ("ID",       r"[A-Za-z_]\w*"),
    ("OP",       r"==|!=|<=|>=|[+\-*/<>=]"),
    ("PUNCT",    r"[(){};,:]"),
    ("NEWLINE",  r"\n"),
    ("SKIP",     r"[ \t\r]+"),
    ("MISMATCH", r"."),
]
MASTER = re.compile("|".join(f"(?P<{n}>{p})" for n, p in TOKEN_SPEC))


def tokenize(source, filename="<input>"):
    tokens = []
    line = 1
    column = 1
    for m in MASTER.finditer(source):
        kind, text = m.lastgroup, m.group()
        if kind == "NEWLINE":
            line += 1
            column = 1
            continue
        if kind in ("SKIP", "COMMENT"):
            column += len(text)
            continue
        if kind == "MISMATCH":
            raise CompileError(
                f"unexpected character {text!r}",
                filename=filename,
                line=line,
                column=column,
                hint="Remove or replace the character.",
            )
        if kind == "ID" and text in KEYWORDS:
            kind = text
        elif kind in ("OP", "PUNCT"):
            kind = text
        tokens.append((kind, text, line, column))
        column += len(text)
    tokens.append(("EOF", "", line, column))
    return tokens
