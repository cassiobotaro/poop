import ast

from poop.validators.base import CollectingValidator, ErrorCollector

# Each dunder a user class must not define, with the sentence that refuses it.
# A deny-list rather than an allow-list: the slots ADR 17 says a class *may*
# define (`doc/adr/0017-a-class-may-not-define-lookup-creation-or-descriptor-dunders.md`) — `__init__`, `__str__`, `__repr__`, `__bool__`, `__hash__`,
# `__len__`, `__call__`, `__iter__`, `__next__`, `__enter__`, `__exit__`, the
# comparisons and some forty operator slots — are the long list, and missing
# one there refuses a legal program, where missing one here leaves a leak the
# wording sweep catches.
_LOOKUP = "it is Python's lookup protocol"
_CREATION = "a class is built from its bases alone"
_DESCRIPTOR = "a POOP object is reached by messages, not by descriptors"
_REFUSED: dict[str, str] = {
    "__getattribute__": (
        f"{_LOOKUP}; define does_not_understand(self, name) "
        f"for the messages the class does not answer"
    ),
    "__getattr__": "define does_not_understand(self, name) instead",
    "__setattr__": f"{_LOOKUP}; set_attr already answers an assignment",
    "__delattr__": f"{_LOOKUP}; del_attr already answers a removal",
    "__dir__": f"{_LOOKUP}; dir already answers the messages an object understands",
    "__new__": _CREATION,
    "__init_subclass__": _CREATION,
    "__class_getitem__": _CREATION,
    "__subclasshook__": _CREATION,
    # Called with the class's native tuple of bases, when an instance is
    # written where a base class belongs.
    "__mro_entries__": _CREATION,
    "__set_name__": _DESCRIPTOR,
    "__get__": _DESCRIPTOR,
    "__set__": _DESCRIPTOR,
    "__delete__": _DESCRIPTOR,
    # It must answer an iterator the event loop drives, which no POOP value
    # is: the loop refuses a POOP iterator with `Task got bad yield`.
    "__await__": "only a coroutine is awaited; an async method answers one",
}

# The dunders Python awaits when it calls them: `obj()` answers whatever
# `__call__` answers, `AsyncWith` awaits `__aenter__` and `__aexit__`, and
# `async for` awaits `__anext__` (ADR 350). Every other slot is called without
# an await, so an async one would hand Python a coroutine where it expects a
# `str`, a `bool` or `None`. `__aiter__` is the exception that yields: an
# async one with `yield` in it answers an async generator when called, which
# is the iterator `async for` wants.
_MAY_BE_ASYNC = frozenset({"__call__", "__anext__", "__aenter__", "__aexit__"})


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


def _is_dunder(name: str) -> bool:
    return len(name) > 4 and name.startswith("__") and name.endswith("__")


class _Visitor(ErrorCollector):
    """Refuses a `def` of a lookup, creation or descriptor dunder, or of
    `__await__`, in a class body, and an `async def` of a dunder Python calls
    without awaiting.

    `no_dunder_attribute` bans *reading* a dunder and `no_dunder_name` a bare
    dunder name, but neither stops a class body from *defining*
    `__getattribute__` and rewiring every message sent to its instances, or
    `__set_name__` and being handed a raw `str` by CPython. The operator and
    protocol slots stay legal: ADR 17 lists them as the ones a class may
    define, and `PoopMeta.__new__` adapts the five CPython reads itself.
    """

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for stmt in node.body:
            match stmt:
                case ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name) if (
                    name in _REFUSED
                ):
                    self.report(
                        f"defining {name} is forbidden — {_REFUSED[name]}", stmt
                    )
                case ast.AsyncFunctionDef(name=name) if (
                    _is_dunder(name)
                    and name not in _MAY_BE_ASYNC
                    and not (name == "__aiter__" and _yields(stmt))
                ):
                    self.report(
                        f"async def {name} is forbidden — Python calls {name} "
                        "without awaiting it; only __call__, __anext__, "
                        "__aenter__ and __aexit__ may be async, and __aiter__ "
                        "when it yields",
                        stmt,
                    )
        self.generic_visit(node)


class NoDunderDefValidator(CollectingValidator):
    visitor = _Visitor
