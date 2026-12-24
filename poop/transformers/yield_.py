import ast
from typing import TYPE_CHECKING

from poop.transformers.base import BaseTransformer, name_at
from poop.types.block import Block
from poop.types.generator import received
from poop.types.meta import generating

if TYPE_CHECKING:
    from collections.abc import Callable


def _generating_block(function: Callable[..., object]) -> Block:
    """A block whose body yields, answering a `Generator` when it is called."""
    return Block(generating(function))


def _yields(node: ast.Lambda) -> bool:
    """Whether `node`'s own body yields, a nested block's `yield` aside."""
    pending: list[ast.AST] = [node.body]
    while pending:
        current = pending.pop()
        if isinstance(current, (ast.Yield, ast.YieldFrom)):
            return True
        if not isinstance(current, ast.Lambda):
            pending.extend(ast.iter_child_nodes(current))
    return False


class _YieldRewriter(ast.NodeTransformer):
    """`yield` answers a POOP value, and a block that yields a `Generator`.

    A method that yields is made to answer a `Generator` where its class is
    built (`poop/types/meta.py`); a block has no class, so it is wrapped
    where it is written (ADR 264).
    """

    def _received(self, node: ast.Yield | ast.YieldFrom) -> ast.AST:
        self.generic_visit(node)
        call = ast.Call(func=name_at("_poop_received", node), args=[node], keywords=[])
        return ast.copy_location(call, node)

    def visit_Yield(self, node: ast.Yield) -> ast.AST:
        # A bare `yield` hands out `None`, POOP's: the parser writes no
        # constant there for `NoneTransformer` to replace, as with a bare
        # `return` (`return_.py`).
        if node.value is None:
            node.value = name_at("_poop_none", node)
        return self._received(node)

    def visit_YieldFrom(self, node: ast.YieldFrom) -> ast.AST:
        return self._received(node)

    def visit_Call(self, node: ast.Call) -> ast.AST:
        # Runs after `BlockTransformer`, which wraps every lambda as
        # `_poop_block(lambda ...)`; a yielding one is wrapped instead.
        self.generic_visit(node)
        match node:
            case ast.Call(
                func=ast.Name(id="_poop_block"), args=[ast.Lambda() as block]
            ) if _yields(block):
                node.func = name_at("_poop_generating_block", node.func)
        return node


class YieldTransformer(BaseTransformer):
    """Makes `yield` answer POOP values and a yielding block a `Generator`.

    The `_poop_none` binding is provided by `NoneTransformer`.
    """

    rewriter = _YieldRewriter
    BINDINGS = {
        "_poop_received": received,
        "_poop_generating_block": _generating_block,
    }
