import ast

from poop.transformers.base import BaseTransformer


def _is_number_literal(node: ast.expr) -> bool:
    # `bool` is not a number literal here: `-True` is sent `negated`, which a
    # `Boolean` answers with the `int` Python gives.
    return isinstance(node, ast.Constant) and type(node.value) in (int, float, complex)


class _UnaryRewriter(ast.NodeTransformer):
    """`-x` → `x.negated()` and `+x` → `x.positive()`, as message sends.

    A negative number literal, `-5`, stays a literal: the literal
    transformers fold it into one value (ADR 263).
    """

    def visit_UnaryOp(self, node: ast.UnaryOp) -> ast.AST:
        self.generic_visit(node)
        match node.op:
            case ast.USub() if not _is_number_literal(node.operand):
                selector = "negated"
            case ast.UAdd():
                selector = "positive"
            case _:
                return node
        call = ast.Call(
            func=ast.Attribute(value=node.operand, attr=selector, ctx=ast.Load()),
            args=[],
            keywords=[],
        )
        return ast.copy_location(call, node)


class UnaryTransformer(BaseTransformer):
    """Rewrites unary minus and plus into messages."""

    rewriter = _UnaryRewriter
