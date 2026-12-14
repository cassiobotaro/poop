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

    def visit_arg(self, node: ast.arg) -> None:  # noqa: ARG002 — the walk stops here
        # An annotation is Python's own notation, `list[int]` included, and
        # is not run unless something asks for it (ADR 356).
        return

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for child in ast.iter_child_nodes(node):
            if child is not node.returns:
                self.visit(child)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        # A base is generic notation too, `Generic[T]` and `Box[int]` (ADR 358).
        for child in ast.iter_child_nodes(node):
            if child not in node.bases:
                self.visit(child)

    def visit_TypeAlias(self, node: ast.TypeAlias) -> None:  # noqa: ARG002 — the walk stops here
        # `type X = list[int]`: the value is not run unless something asks (ADR 358).
        return

    def visit_type_param(self, node: ast.type_param) -> None:  # noqa: ARG002 — the walk stops here
        # A type parameter's bound and default are not run unless asked (ADR 358).
        return

    visit_TypeVar = visit_ParamSpec = visit_TypeVarTuple = visit_type_param

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.visit(node.target)
        if node.value is not None:
            self.visit(node.value)

    def visit_Call(self, node: ast.Call) -> None:
        # `Box[int](3)` names a generic class with its type arguments, as a
        # base does; a value read this way is refused when it runs (ADR 366).
        func = node.func
        if (
            isinstance(func, ast.Subscript)
            and isinstance(func.ctx, ast.Load)
            and not _is_slice(func.slice)
        ):
            self.visit(func.value)
            self.visit(func.slice)
            for argument in [*node.args, *node.keywords]:
                self.visit(argument)
            return
        self.generic_visit(node)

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
