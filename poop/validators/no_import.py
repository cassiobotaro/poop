from typing import TYPE_CHECKING

from poop.validators.base import CollectingValidator, ErrorCollector

if TYPE_CHECKING:
    import ast

_MESSAGE = (
    "import is forbidden — POOP is the language, not the library; "
    "the only names it injects (Try, With, Async, AsyncWith, Math) are already in scope"
)

# `math` is the one module POOP mirrors (ADR 94), so the reader who reaches for
# it is told its spelling rather than that it does not exist.
_MATH_MESSAGE = (
    "import is forbidden — math is already in scope as Math, as in Math.sqrt(2)"
)


def _is_math(module: str | None) -> bool:
    return module is not None and (module == "math" or module.startswith("math."))


class _Visitor(ErrorCollector):
    def visit_Import(self, node: ast.Import) -> None:
        math = any(_is_math(alias.name) for alias in node.names)
        self.report(_MATH_MESSAGE if math else _MESSAGE, node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        self.report(_MATH_MESSAGE if _is_math(node.module) else _MESSAGE, node)


class NoImportValidator(CollectingValidator):
    visitor = _Visitor
