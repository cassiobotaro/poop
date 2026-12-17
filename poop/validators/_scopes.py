"""Which names a program binds, scope by scope, as Python resolves them.

A builtin a validator refuses (`id`, `type`, `max`) is a name like any other
once the program binds it: `id: int = 0` in a dataclass, `def __init__(self,
id)`, `max = xs.max()`. Python reads such a name from the program's own
binding, and only an unbound one reaches the builtin (ADR 276).

`ScopeTracker` answers, at each `ast.Name` it visits, whether a scope the
read can see binds that name: its own, or an enclosing function's or the
module's. A class body's names are seen by the class body alone, as Python
resolves them.
"""

import ast
from typing import ClassVar


def _parameters(arguments: ast.arguments) -> set[str]:
    every = [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]
    if arguments.vararg is not None:
        every.append(arguments.vararg)
    if arguments.kwarg is not None:
        every.append(arguments.kwarg)
    return {argument.arg for argument in every}


class _Binder(ast.NodeVisitor):
    """The names one scope binds, its nested scopes' own aside."""

    def __init__(self) -> None:
        self.bound: set[str] = set()

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self.bound.add(node.id)

    # A nested function or class binds its own name here; what it binds
    # inside is its own scope's. Its decorators, defaults and bases run here.
    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.bound.add(node.name)
        for child in [*node.decorator_list, *node.bases, *node.keywords]:
            self.visit(child)

    def _function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.bound.add(node.name)
        for child in [*node.decorator_list, *node.args.defaults]:
            self.visit(child)
        self._defaults(node.args.kw_defaults)

    visit_FunctionDef = visit_AsyncFunctionDef = _function

    def visit_Lambda(self, node: ast.Lambda) -> None:
        for child in node.args.defaults:
            self.visit(child)
        self._defaults(node.args.kw_defaults)

    def _defaults(self, defaults: list[ast.expr | None]) -> None:
        for default in defaults:
            if default is not None:
                self.visit(default)

    def visit_TypeAlias(self, node: ast.TypeAlias) -> None:
        self.visit(node.name)


def _own_bindings(scope: ast.AST) -> set[str]:
    binder = _Binder()
    body: list[ast.AST]
    if isinstance(scope, ast.Lambda):
        binder.bound |= _parameters(scope.args)
        body = [scope.body]
    elif isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
        binder.bound |= _parameters(scope.args)
        body = list(scope.body)
    else:
        body = list(getattr(scope, "body", []))
    for statement in body:
        binder.visit(statement)
    return binder.bound


class ScopeTracker(ast.NodeVisitor):
    """A visitor that knows, at each node, which names are bound for it.

    A subclass calls `is_bound(name)` while it visits; the answer follows
    Python's rule: the current scope, then each enclosing function scope, then
    the module, with a class body's names visible only inside that body.
    """

    # Whether a function's return annotation is visited. A subclass that
    # leaves annotations alone also skips `visit_arg` and `visit_AnnAssign`'s
    # annotation itself.
    reads_annotations: ClassVar[bool] = True

    def __init__(self) -> None:
        super().__init__()
        self._scopes: list[tuple[ast.AST, set[str]]] = []

    def is_bound(self, name: str) -> bool:
        for depth, (scope, names) in enumerate(reversed(self._scopes)):
            # An enclosing class body is not a scope its methods see.
            if depth and isinstance(scope, ast.ClassDef):
                continue
            if name in names:
                return True
        return False

    def visit_Module(self, node: ast.Module) -> None:
        self._within(node, list(node.body))

    def _within(self, scope: ast.AST, body: list[ast.AST]) -> None:
        self._scopes.append((scope, _own_bindings(scope)))
        try:
            for child in body:
                self.visit(child)
        finally:
            self._scopes.pop()

    def _read_here(self, nodes: list[ast.expr | None]) -> None:
        for node in nodes:
            if node is not None:
                self.visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        # Decorators and bases are read in the enclosing scope.
        self._read_here([*node.decorator_list, *node.bases])
        self._read_here([keyword.value for keyword in node.keywords])
        self._within(node, list(node.body))

    def _function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        # Decorators and defaults are read in the enclosing scope.
        self._read_here([*node.decorator_list, *node.args.defaults])
        self._read_here(list(node.args.kw_defaults))
        returns: list[ast.AST] = (
            [] if node.returns is None or not self.reads_annotations else [node.returns]
        )
        self._within(node, [node.args, *node.body, *returns])

    visit_FunctionDef = visit_AsyncFunctionDef = _function

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self._read_here([*node.args.defaults, *node.args.kw_defaults])
        self._within(node, [node.args, node.body])

    def visit_arguments(self, node: ast.arguments) -> None:
        # Defaults were read in the enclosing scope; annotations stay.
        for argument in [*node.posonlyargs, *node.args, *node.kwonlyargs]:
            self.visit(argument)
        for argument in (node.vararg, node.kwarg):
            if argument is not None:
                self.visit(argument)
