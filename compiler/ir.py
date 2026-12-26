"""Typed, backend-neutral program representation."""
from dataclasses import dataclass
from .ast_nodes import Function


@dataclass
class IRFunction:
    source: Function
    locals: set
    parameter_names: list

    @property
    def name(self):
        return self.source.name

    @property
    def parameters(self):
        return self.source.parameters

    @property
    def return_type(self):
        return self.source.return_type

    @property
    def body(self):
        return self.source.body


@dataclass
class IRProgram:
    body: list
    globals: set
    functions: list
    types: dict


def lower_to_ir(program, analysis):
    functions = [
        IRFunction(
            source=node,
            locals=analysis.functions[node.name].locals,
            parameter_names=analysis.functions[node.name].parameter_names,
        )
        for node in program.body
        if isinstance(node, Function)
    ]
    statements = [node for node in program.body if not isinstance(node, Function)]
    return IRProgram(statements, analysis.globals, functions, analysis.types)
