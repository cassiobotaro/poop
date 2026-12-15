import ast

from poop.transformers.base import BaseTransformer, name_at


def _yields(function: ast.AsyncFunctionDef) -> bool:
    """Whether `function` itself yields, not a function or block inside it."""
    pending: list[ast.AST] = list(function.body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.Yield, ast.YieldFrom)):
            return True
        if not isinstance(
            node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
        ):
            pending.extend(ast.iter_child_nodes(node))
    return False


class _ReturnRewriter(ast.NodeTransformer):
    """Make every method answer a POOP value, never raw Python `None`.

    A method that falls off the end or uses a bare `return` answers
    CPython's implicit `None` — a raw `NoneType` on which `.is_none()`,
    `.print()`, `.if_none(...)` all crash. Rewrite bare `return` to
    `return _poop_none` and append `return _poop_none` when a function
    body does not already end in a `return`/`raise`.

    `__init__` is skipped: CPython raises `TypeError: __init__() should
    return None` for a non-`None` return, and POOP's `none` is not raw
    `None`. So is an async method that yields: Python refuses a `return`
    with a value in an async generator (ADR 267). A generator's `return
    none` is what its `StopIteration` carries, which `Generator` reads as
    no value. Loops/`if`/`with` are forbidden, so a `return` is always a
    direct body statement and an appended trailing return is unreachable
    when the body already returns.
    """

    def _visit_def(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> ast.AST:
        # Process nested functions/classes first.
        self.generic_visit(node)
        if node.name == "__init__":
            return node
        if isinstance(node, ast.AsyncFunctionDef) and _yields(node):
            return node
        for stmt in node.body:
            if isinstance(stmt, ast.Return) and stmt.value is None:
                stmt.value = name_at("_poop_none", stmt)
        # A parsed body is never empty, so the last statement always exists.
        if not isinstance(node.body[-1], (ast.Return, ast.Raise)):
            node.body.append(
                ast.copy_location(ast.Return(value=name_at("_poop_none", node)), node)
            )
        return node

    visit_FunctionDef = visit_AsyncFunctionDef = _visit_def


class ReturnTransformer(BaseTransformer):
    """Rewrites implicit/bare returns to answer POOP `none`.

    The `_poop_none` binding is provided by `NoneTransformer`.
    """

    rewriter = _ReturnRewriter
