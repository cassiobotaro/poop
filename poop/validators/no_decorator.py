import ast

from poop.validators.base import CollectingValidator, ErrorCollector

# The three ADR 18 reasons about and allows
# (`doc/adr/0018-class-machinery-is-accepted-only-where-it-was-argued-for.md`):
# "class-definition decorators, not runtime operations on values". They are
# also exactly the three non-machinery entries in `_ALLOWED_BUILTINS`.
ALLOWED = ("staticmethod", "classmethod", "property")

# The one decorator a class takes, bare or called
# (`doc/adr/0130-dataclass-is-the-one-decorator-a-class-takes.md`). Its
# arguments configure the class being defined, as a class body does, so the
# called form is definition too, where `@property(...)` is a runtime call.
CLASS_DECORATOR = "dataclass"


def _spelling(node: ast.expr) -> str:
    """How the decorator was written, for the message that refuses it."""
    match node:
        case ast.Name(id=name):
            return name
        case ast.Attribute(value=value, attr=attr):
            return f"{_spelling(value)}.{attr}"
        case ast.Call(func=func):
            return f"{_spelling(func)}(...)"
        case _:
            return ast.unparse(node)


class _NoDecoratorVisitor(ErrorCollector):
    """Refuses every decorator but the three method ones and `@dataclass`.

    `@` applies an arbitrary expression, which is a function call written as
    syntax rather than sent as a message — the shape `no_subscript`,
    `no_fstring` and `no_if` exist to remove. Without this check a plain
    block silently replaces a method:

        twice = lambda f: (lambda: 2)

        class Foo(Object):
            @twice
            def bar():
                return 1

        Foo.bar().print()   ->  2

    A bare `ast.Name` among the three is the whole allowance: `@property` is
    accepted, `@property(...)`, `@a.b` and `@twice` are not. The call form is
    refused even for the three — `@staticmethod(...)` is a runtime call, which
    is the distinction the allowance rests on.
    """

    def _check_class(self, node: ast.ClassDef) -> None:
        for decorator in node.decorator_list:
            target = decorator.func if isinstance(decorator, ast.Call) else decorator
            if isinstance(target, ast.Name) and target.id == CLASS_DECORATOR:
                continue
            self.report(
                f"decorator @{_spelling(decorator)} is forbidden on a class — "
                f"only @{CLASS_DECORATOR} and @{CLASS_DECORATOR}(...) are allowed",
                decorator,
            )

    def _check(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Name) and decorator.id in ALLOWED:
                continue
            self.report(
                f"decorator @{_spelling(decorator)} is forbidden — "
                f"send the message instead; only @{', @'.join(ALLOWED)} are allowed",
                decorator,
            )

    def _visit_decorated(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self._check(node)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._check_class(node)
        self.generic_visit(node)

    # Every function node that carries a `decorator_list`. `async def` is
    # rejected by `no_async` in its own right, but a decorator on one must not
    # slip through on the way.
    visit_FunctionDef = visit_AsyncFunctionDef = _visit_decorated


class NoDecoratorValidator(CollectingValidator):
    visitor = _NoDecoratorVisitor
