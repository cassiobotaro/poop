import ast

from poop.transformers.base import BaseTransformer, name_at
from poop.types.object import remove_attribute


def _targets(targets: list[ast.expr]) -> list[ast.expr]:
    """Each target `del` removes, in order, with tuple and list targets opened."""
    flat: list[ast.expr] = []
    for target in targets:
        if isinstance(target, (ast.Tuple, ast.List)):
            flat.extend(_targets(target.elts))
        else:
            flat.append(target)
    return flat


class _DelRewriter(ast.NodeTransformer):
    """`del obj.name` → `_poop_del_attr(obj, "name")`, one statement per target.

    CPython's own refusals name the receiver as `'list' object` and the class
    as `type object 'C'`, phrases no program writes, and the place to reword
    them is the removal itself, not an `Object.__delattr__` (see
    `remove_attribute`). A `del` of names stays a `del`, in place among the
    attribute targets, since Python removes its targets from left to right.

    A name the compiler would mangle, `self.__count` in `class C`, is mangled
    here, since a `str` constant reaches no mangling (ADR 261).
    """

    def __init__(self) -> None:
        self._classes: list[str] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
        self._classes.append(node.name)
        self.generic_visit(node)
        self._classes.pop()
        return node

    def _mangled(self, attr: str) -> str:
        if not self._classes or not attr.startswith("__") or attr.endswith("__"):
            return attr
        owner = self._classes[-1].lstrip("_")
        return f"_{owner}{attr}" if owner else attr

    def visit_Delete(self, node: ast.Delete) -> list[ast.stmt]:
        self.generic_visit(node)
        statements: list[ast.stmt] = []
        names: list[ast.expr] = []
        for target in _targets(node.targets):
            if not isinstance(target, ast.Attribute):
                names.append(target)
                continue
            if names:
                statements.append(ast.copy_location(ast.Delete(targets=names), node))
                names = []
            call = ast.Call(
                func=name_at("_poop_del_attr", target),
                args=[target.value, ast.Constant(self._mangled(target.attr))],
                keywords=[],
            )
            statements.append(ast.copy_location(ast.Expr(value=call), target))
        if names:
            statements.append(ast.copy_location(ast.Delete(targets=names), node))
        return statements


class DelTransformer(BaseTransformer):
    """Removes an attribute through `remove_attribute`, as `del_attr` does."""

    rewriter = _DelRewriter
    BINDINGS = {"_poop_del_attr": remove_attribute}
