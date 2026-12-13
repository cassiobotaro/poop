from typing import TYPE_CHECKING

from poop.validators.base import CollectingValidator, ErrorCollector

if TYPE_CHECKING:
    import ast


class _NoAsyncYieldVisitor(ErrorCollector):
    """A `yield` whose nearest function is an `async def`.

    A method or block that yields answers a `Generator` (ADR 347); an async
    one would answer CPython's async generator, which no POOP value wraps.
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

    def _yield(self, node: ast.Yield | ast.YieldFrom, word: str) -> None:
        if self._async and self._async[-1]:
            self.report(
                f"{word} in an async method is forbidden — yield from a method "
                "defined with def, which answers a generator",
                node,
            )
        self.generic_visit(node)

    def visit_Yield(self, node: ast.Yield) -> None:
        self._yield(node, "yield")

    def visit_YieldFrom(self, node: ast.YieldFrom) -> None:
        self._yield(node, "yield from")


class NoYieldValidator(CollectingValidator):
    visitor = _NoAsyncYieldVisitor
