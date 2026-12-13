from typing import TYPE_CHECKING

from poop.validators.base import CollectingValidator, ErrorCollector

if TYPE_CHECKING:
    import ast


class _NoAsyncYieldVisitor(ErrorCollector):
    """A `yield from` whose nearest function is an `async def`.

    A method or block that yields answers a `Generator` (ADR 347), an async
    method an `AsyncGenerator` (ADR 350). Python refuses `yield from` in an
    async function, and CPython's own sentence would reach the program as a
    syntax error with no remedy.
    """

    def __init__(self) -> None:
        super().__init__()
        self._async: list[bool] = []

    def _function(self, node: ast.AST, *, is_async: bool) -> None:
        self._async.append(is_async)
        self.generic_visit(node)
        self._async.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._function(node, is_async=False)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._function(node, is_async=True)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._function(node, is_async=False)

    def visit_YieldFrom(self, node: ast.YieldFrom) -> None:
        if self._async and self._async[-1]:
            self.report(
                "yield from in an async method is forbidden, as in Python — "
                "yield each value with yield",
                node,
            )
        self.generic_visit(node)


class NoYieldValidator(CollectingValidator):
    visitor = _NoAsyncYieldVisitor
