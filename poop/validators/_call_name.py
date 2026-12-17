import ast
from typing import TYPE_CHECKING, ClassVar

from poop.validators._scopes import ScopeTracker
from poop.validators.base import CollectingValidator, ErrorCollector, collect_errors

if TYPE_CHECKING:
    from poop.errors import ValidationError


class _Visitor(ScopeTracker, ErrorCollector):
    def __init__(self, forbidden: frozenset[str], message: str) -> None:
        super().__init__()
        self._forbidden = forbidden
        self._message = message

    # An annotation names a type and is not run unless something asks for it,
    # so `cls: type` and `kind: type[Shape]` read no builtin (ADR 289).
    reads_annotations = False

    def visit_arg(self, node: ast.arg) -> None:  # noqa: ARG002 — the walk stops here
        return

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.visit(node.target)
        if node.value is not None:
            self.visit(node.value)

    def visit_TypeAlias(self, node: ast.TypeAlias) -> None:
        # `type K = type[int]`: the value is notation, as an annotation is.
        self.visit(node.name)

    def visit_Name(self, node: ast.Name) -> None:
        # A name the program binds is its own, as in Python: only a read that
        # would reach the builtin is refused (ADR 276).
        if (
            node.id in self._forbidden
            and isinstance(node.ctx, ast.Load)
            and not self.is_bound(node.id)
        ):
            self.report(self._message.format(name=node.id), node)
        self.generic_visit(node)


class CallNameValidator(CollectingValidator):
    """Forbids referencing a builtin by name.

    Rejects every read of a forbidden builtin — call (`len(xs)`), alias
    (`f = len`), argument (`xs.map(len)`), decorator or default — that no
    binding of the program's own answers. A name the program binds, a field
    `id: int = 0`, a parameter `type` or a variable `max`, is the program's,
    as it is in Python, and reading it is not the builtin (ADR 276).
    Method substitutes are unaffected: `xs.len()` / `n.hex()` are
    `ast.Attribute` nodes and keyword-argument names are not `Name` nodes.

    A subclass sets `forbidden` and `message`; `{name}` in the message is the
    name that was used.
    """

    # Read by the REPL's `:explain`, which derives its topic list from the
    # validators themselves. A name banned here but missing there gets
    # answered with "it may simply be allowed" — the opposite of the truth.
    forbidden: ClassVar[frozenset[str]]
    message: ClassVar[str]

    def collect(self, tree: ast.Module) -> list[ValidationError]:
        return collect_errors(_Visitor(self.forbidden, self.message), tree, self.name)
