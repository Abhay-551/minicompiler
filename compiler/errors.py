class CompileError(Exception):
    """Raised for lexical, syntax, or semantic source errors."""

    def __init__(self, message, filename="<input>", line=None, column=None, hint=None):
        self.message = message
        self.filename = filename
        self.line = line
        self.column = column
        self.hint = hint
        self.source = None
        super().__init__(self._format())

    def attach_source(self, source):
        self.source = source
        self.args = (self._format(),)
        return self

    def _format(self):
        location = ""
        if self.line is not None:
            location = f"{self.filename}:{self.line}"
            if self.column is not None:
                location += f":{self.column}"
        prefix = f"{location}: " if location else ""
        text = f"{prefix}{self.message}"
        if self.source is not None and self.line is not None:
            lines = self.source.splitlines()
            if 1 <= self.line <= len(lines):
                number = str(self.line)
                text += f"\n {number} | {lines[self.line - 1]}"
                if self.column is not None:
                    text += f"\n {' ' * len(number)} | {' ' * max(0, self.column - 1)}^"
        if self.hint:
            text += f"\n  hint: {self.hint}"
        return text
