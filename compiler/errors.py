class CompileError(Exception):
    """Raised for lexical, syntax, or semantic source errors."""

    def __init__(self, message, filename="<input>", line=None, column=None, hint=None):
        self.message = message
        self.filename = filename
        self.line = line
        self.column = column
        self.hint = hint
        location = ""
        if line is not None:
            location = f"{filename}:{line}"
            if column is not None:
                location += f":{column}"
        prefix = f"{location}: " if location else ""
        text = f"{prefix}{message}"
        if hint:
            text += f"\n  hint: {hint}"
        super().__init__(text)
