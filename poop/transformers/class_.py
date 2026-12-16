import ast

from poop.transformers.base import BaseTransformer, name_at
from poop.types._bases import poop_bases
from poop.types.object import Object

# The spellings of `Object` a base list may hold, before or after
# `ObjectTransformer` rewrites them: a base that is plainly POOP's own.
_OBJECT_NAMES = frozenset({"object", "Object", "_poop_object"})


def _names_object(base: ast.expr) -> bool:
    return isinstance(base, ast.Name) and base.id in _OBJECT_NAMES


class _ClassRewriter(ast.NodeTransformer):
    def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
        self.generic_visit(node)
        # Only the implicit base is this rewriter's: an explicit `object` or
        # `Object` in a base list is rewritten by `ObjectTransformer`, which
        # handles both spellings in every position.
        if not node.bases:
            node.bases = [name_at("_poop_object", node)]
        elif not all(_names_object(base) for base in node.bases):
            # `class Box(Typing.Generic[T])` names only Python's classes;
            # `_poop_bases` adds `Object` where no base brings it (ADR 275).
            call = ast.Call(
                func=name_at("_poop_bases", node), args=node.bases, keywords=[]
            )
            node.bases = [ast.copy_location(ast.Starred(call, ast.Load()), node)]
        return node


class ClassTransformer(BaseTransformer):
    """Implicitly injects Object as base class when none is specified.

    Rewrites:
        class Foo:         → class Foo(Object):
        class Foo(Bar):    → class Foo(*_poop_bases(Bar)), which adds Object
                             only where Bar does not already extend it

    `class Foo(object)` is `ObjectTransformer`'s, which rewrites the name
    wherever it appears.

    This mirrors Python 3's implicit inheritance from `object`, but uses
    POOP's Object so user classes gain print(), is_none(), not_none(),
    class_name(), is_instance(), etc.
    """

    rewriter = _ClassRewriter
    BINDINGS = {"_poop_object": Object, "_poop_bases": poop_bases}
