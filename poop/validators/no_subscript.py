import ast

from poop.validators.base import CollectingValidator, ErrorCollector


def _is_slice(node: ast.expr) -> bool:
    # A single-axis slice (`obj[a:b]`) is an `ast.Slice`; a multi-axis
    # slice (`obj[a:b, c:d]`) parses as an `ast.Tuple` whose elements
    # include `ast.Slice` nodes, so both must map to the slice guidance.
    if isinstance(node, ast.Slice):
        return True
    return isinstance(node, ast.Tuple) and any(
        isinstance(elt, ast.Slice) for elt in node.elts
    )


class _NoSubscriptVisitor(ErrorCollector):
    """Refuses `obj[key]`, naming the substitute for what the program *did*.

    A reader's substitute is wrong for a write: answering `xs[0] = 9` or
    `d["a"] = 1` with "use obj.at(key) instead" is advice that reads where
    the program wrote, so a reader who follows it gets a value back, or a
    `KeyError`, for a program that was trying to store. The context is right
    there on the node: an `ast.Store` target is an assignment, and `at_put`
    is the message it wants. See
    `doc/adr/0024-str-and-dict-join-the-iterable-mixin-subscripts-follow-the-ast-context.md`.
    """

    def visit_Subscript(self, node: ast.Subscript) -> None:
        self.report(self._refusal(node), node)
        self.generic_visit(node)

    @staticmethod
    def _refusal(node: ast.Subscript) -> str:
        slicing = _is_slice(node.slice)
        if isinstance(node.ctx, ast.Store):
            return (
                "slice assignment obj[start:stop] = value is forbidden — "
                "replace elements one at a time with obj.at_put(index, value)"
                if slicing
                else "subscript obj[key] = value is forbidden — "
                "use obj.at_put(key, value) instead"
            )
        # `del obj[key]` removes the entry, which is what `pop` does (ADR 344).
        if isinstance(node.ctx, ast.Del):
            return (
                "del obj[start:stop] is forbidden — "
                "remove elements one at a time with obj.pop(index)"
                if slicing
                else "del obj[key] is forbidden — use obj.pop(key) instead"
            )
        # A slice *read* has its own message; a slice write has no whole-slice
        # substitute, so the store branch says what can be done instead.
        return (
            "slice obj[start:stop:step] is forbidden — use obj.slice(start, stop) or obj.slice(start, stop, step) instead"
            if slicing
            else "subscript obj[key] is forbidden — use obj.at(key) instead"
        )


class NoSubscriptValidator(CollectingValidator):
    visitor = _NoSubscriptVisitor
