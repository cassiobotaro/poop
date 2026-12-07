from typing import TYPE_CHECKING

from poop.validators.base import CollectingValidator, ErrorCollector

if TYPE_CHECKING:
    import ast

_MESSAGE = (
    "import is forbidden — POOP is the language, not the library; "
    "the only names it injects (Try, With, Async, AsyncWith, Math, Decimal) are already in scope"
)

# The modules POOP mirrors (ADR 94, ADR 97), each with the class it is in
# scope as and a send to show: the reader who reaches for one is told its
# spelling rather than that it does not exist.
_MIRRORED: dict[str, tuple[str, str]] = {
    "math": ("Math", "Math.sqrt(2)"),
    "decimal": ("Decimal", 'Decimal("1.10")'),
}


def _sentence(module: str | None) -> str | None:
    if module is None:
        return None
    mirrored = _MIRRORED.get(module.partition(".")[0])
    if mirrored is None:
        return None
    name, send = mirrored
    return f"import is forbidden — {module.partition('.')[0]} is already in scope as {name}, as in {send}"


class _Visitor(ErrorCollector):
    def visit_Import(self, node: ast.Import) -> None:
        named = (_sentence(alias.name) for alias in node.names)
        self.report(next((s for s in named if s is not None), _MESSAGE), node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        self.report(_sentence(node.module) or _MESSAGE, node)


class NoImportValidator(CollectingValidator):
    visitor = _Visitor
