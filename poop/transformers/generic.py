import ast
from typing import TypeIs

from poop.transformers.base import BaseTransformer, name_at
from poop.types._generic import specialized


def _is_specialization(node: ast.expr) -> TypeIs[ast.Subscript]:
    """`X[args]` read, with no slice in it: Python's notation for type arguments."""
    return (
        isinstance(node, ast.Subscript)
        and isinstance(node.ctx, ast.Load)
        and not isinstance(node.slice, ast.Slice)
        and not (
            isinstance(node.slice, ast.Tuple)
            and any(isinstance(element, ast.Slice) for element in node.slice.elts)
        )
    )


def _specialized(node: ast.Subscript) -> ast.Call:
    call = ast.Call(
        func=name_at("_poop_specialized", node),
        args=[node.value, node.slice],
        keywords=[],
    )
    return ast.copy_location(call, node)


class _GenericRewriter(ast.NodeTransformer):
    def visit_Call(self, node: ast.Call) -> ast.AST:
        self.generic_visit(node)
        if _is_specialization(node.func):
            node.func = _specialized(node.func)
        return node

    def visit_ClassDef(self, node: ast.ClassDef) -> ast.AST:
        self.generic_visit(node)
        # `ClassTransformer` has handed an explicit base list to `_poop_bases`.
        for base in node.bases:
            if (
                isinstance(base, ast.Starred)
                and isinstance(base.value, ast.Call)
                and isinstance(base.value.func, ast.Name)
                and base.value.func.id == "_poop_bases"
            ):
                base.value.args = [
                    _specialized(argument) if _is_specialization(argument) else argument
                    for argument in base.value.args
                ]
        return node


class GenericTransformer(BaseTransformer):
    """Reads a class's type arguments through `specialized` (ADR 283).

    Rewrites, last in the pipeline, so every earlier rewrite of the subscript
    has run:
        Box[int](3)              → _poop_specialized(Box, int)(3)
        class IntStack(Stack[int]) → its base, _poop_specialized(Stack, int)

    A subscript anywhere else is refused by `no_subscript`.
    """

    rewriter = _GenericRewriter
    BINDINGS = {"_poop_specialized": specialized}
