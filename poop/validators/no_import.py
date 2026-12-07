from typing import TYPE_CHECKING

from poop.validators.base import CollectingValidator, ErrorCollector

if TYPE_CHECKING:
    import ast

_MESSAGE = (
    "import is forbidden — POOP is the language, not the library; "
    "the only names it injects (Try, With, Async, AsyncWith, Math, Random, "
    "Statistics, String) "
    "are already in scope"
)

# The modules POOP mirrors (ADRs 94, 95, 96 and 102), each with the sentence that tells
# the reader who reaches for one its spelling rather than that it does not
# exist.
_MIRRORED: dict[str, str] = {
    "math": "import is forbidden — math is already in scope as Math, "
    "as in Math.sqrt(2)",
    "random": "import is forbidden — random is already in scope as Random, "
    "as in Random.randint(1, 6)",
    "statistics": "import is forbidden — statistics is already in scope as "
    "Statistics, as in Statistics.mean([1, 2, 3])",
    "string": "import is forbidden — string is already in scope as String, "
    'as in String.capwords("hello world")',
}


def _mirror(module: str | None) -> str | None:
    """The sentence for an import of a mirrored module or a submodule of one."""
    if module is None:
        return None
    return _MIRRORED.get(module.partition(".")[0])


class _Visitor(ErrorCollector):
    def visit_Import(self, node: ast.Import) -> None:
        named = (_mirror(alias.name) for alias in node.names)
        self.report(next((m for m in named if m), _MESSAGE), node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        self.report(_mirror(node.module) or _MESSAGE, node)


class NoImportValidator(CollectingValidator):
    visitor = _Visitor
