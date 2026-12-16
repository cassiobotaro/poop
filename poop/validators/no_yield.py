import ast

from poop.validators.base import CollectingValidator, ErrorCollector

# Messages that run the block they are sent and walk no generator it answers:
# a loop, a branch, a nil test, a `Try` clause, a short-circuit operand.
_RUNS_ITS_BLOCK = frozenset(
    {
        "do",
        "while_true",
        "while_false",
        "if_true",
        "if_false",
        "if_true_if_false",
        "if_false_if_true",
        "if_none",
        "if_not_none",
        "and_",
        "or_",
        "except_",
        "except_star",
        "else_",
        "finally_",
    }
)


def _runner(call: ast.Call) -> str | None:
    """How a refusal names the message `call` sends, if it runs its blocks."""
    func = call.func
    if isinstance(func, ast.Attribute) and func.attr in _RUNS_ITS_BLOCK:
        return f"#{func.attr}"
    if isinstance(func, ast.Name) and func.id == "Try":
        return "Try"
    return None


class _NoYieldVisitor(ErrorCollector):
    """A `yield` that cannot reach the method the program wrote it in.

    A method or block that yields answers a `Generator` (ADR 264), an async
    method an `AsyncGenerator` (ADR 267). Two yields still cannot work:

    - A `yield from` whose nearest function is an `async def`. Python refuses
      it, and CPython's own sentence would reach the program as a syntax error
      with no remedy.
    - A `yield` whose nearest function is a block sent to a loop, a branch or
      a `Try` (ADR 278). The block becomes a generator of its own that the
      message never walks, so the method yields nothing, and a `while_true`
      whose body yields never runs it and never ends.
    """

    def __init__(self) -> None:
        super().__init__()
        # Each enclosing function: whether it is async, and the message it is
        # a block sent to when that message runs its blocks.
        self._functions: list[tuple[bool, str | None]] = []
        self._sent_to: dict[int, str] = {}

    def _function(self, node: ast.AST, *, is_async: bool) -> None:
        self._functions.append((is_async, self._sent_to.pop(id(node), None)))
        self.generic_visit(node)
        self._functions.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._function(node, is_async=False)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._function(node, is_async=True)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._function(node, is_async=False)

    def visit_Call(self, node: ast.Call) -> None:
        runner = _runner(node)
        if runner is not None:
            for value in [*node.args, *(keyword.value for keyword in node.keywords)]:
                if isinstance(value, ast.Lambda):
                    self._sent_to[id(value)] = runner
        self.generic_visit(node)

    def _yields(self, node: ast.Yield | ast.YieldFrom) -> None:
        if not self._functions:
            return
        is_async, runner = self._functions[-1]
        if runner is not None:
            self.report(
                f"yield in a block sent to {runner} makes the block a generator "
                f"{runner} never walks, so the method yields nothing — yield from "
                "the method itself, as in yield from xs.select(lambda x: …)",
                node,
            )
        elif is_async and isinstance(node, ast.YieldFrom):
            self.report(
                "yield from in an async method is forbidden, as in Python — "
                "yield each value with yield",
                node,
            )

    def visit_Yield(self, node: ast.Yield) -> None:
        self._yields(node)
        self.generic_visit(node)

    def visit_YieldFrom(self, node: ast.YieldFrom) -> None:
        self._yields(node)
        self.generic_visit(node)


class NoYieldValidator(CollectingValidator):
    visitor = _NoYieldVisitor
