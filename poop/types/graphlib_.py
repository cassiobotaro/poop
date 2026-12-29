"""`Graphlib`, the injected class that mirrors Python's `graphlib` module.

Built as `Statistics` is
(`doc/adr/0134-graphlib-is-an-injected-class-mirroring-the-graphlib-module.md`):
the module's two names, `TopologicalSorter` and `CycleError`, are attributes
of the class. `TopologicalSorter` is a POOP type that wraps the native sorter
and answers its methods as messages. A node is the POOP object the program
gave, so `get_ready` answers the very objects `add` was sent.
"""

import graphlib
import re
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._hooked import begun, crossing, past
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.exceptions import module_mirror
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.none import none
from poop.types.object import Object
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


_CYCLE_ARGUMENTS = 2


def _cycle_text(self: BaseException) -> str:
    # CPython's sentence is the tuple of its two arguments, `('nodes are in a
    # cycle', ['a', 'b', 'a'])`; the message writes the cycle into one sentence.
    args: tuple[object, ...] = vars(BaseException)["args"].__get__(self)
    if len(args) != _CYCLE_ARGUMENTS:
        return Exception.__str__(self)
    text, nodes = args
    return f"{text}: {nodes!r}"


# `graphlib.CycleError` is a `ValueError`, so its mirror is built under
# `ValueError`'s, as `Statistics.StatisticsError` is: `except_(ValueError, …)`
# catches it, as `except ValueError` does. It is reached as
# `Graphlib.CycleError`, never as a bare name, so it stays out of `MIRRORS`.
CycleError = module_mirror(graphlib.CycleError, "ValueError", {"__str__": _cycle_text})


def _cycle(exc: graphlib.CycleError) -> Exception:
    text, nodes = exc.args
    return CycleError(text, List(*nodes))


_CALL = re.compile(r"\b([a-z_]+)\(\)")


def _as_sends(text: str) -> str:
    # `prepare() must be called first`, `was not added using add()`: CPython
    # names the methods as calls, and POOP names a message by its selector.
    return _CALL.sub(r"#\1", text).replace("must be called", "must be sent")


def _answer[R](fn: Callable[..., R], *args: object) -> R:
    """`fn`'s answer, with `graphlib`'s refusals raised as their mirrors.

    `graphlib`'s sentences name the node at fault in its POOP spelling and
    the message a program sends (`prepare() must be called first`), so they
    pass through unchanged (ADR 38).
    """
    try:
        return fn(*args)
    except graphlib.CycleError as exc:
        reraise_programs_own(exc)
        raise _cycle(exc) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrors.ValueError(_as_sends(str(exc))) from None


def _predecessors(value: object) -> list[object]:
    return list(a_collection(value, "TopologicalSorter"))


class StaticOrder(_IteratorBase[Object], name="static_order"):
    """The one-shot walk `static_order` answers, where Python's is a generator.

    Named after the message, as `Heapq.merge`'s walk is: POOP has no
    generators to name it after.
    """

    __slots__ = ()


def _node(value: object) -> object:
    return value


# What a sorter asks itself for: making one adds each node of its graph, and
# `static_order` walks it by the four others. A node is the program's own value.
_HOOKS = {name: crossing(name, _node, _node) for name in ("add", "done", "prepare")} | {
    "get_ready": crossing("get_ready", _node, tuple),
    "is_active": crossing("is_active"),
}


@final
class TopologicalSorter(Object, name="TopologicalSorter"):
    """A graph to sort: `Graphlib.TopologicalSorter({"b": ["a"]})`."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: graphlib.TopologicalSorter[Any]

    def __init__(self, graph: object = None) -> None:
        begun(self, graphlib.TopologicalSorter, _HOOKS)()
        if _is_absent(graph):
            return
        entries = entries_of(graph)
        if entries is None:
            raise mirrors.TypeError(
                "#TopologicalSorter's graph must be a dict, "
                f"got {article(type(graph).__name__)}"
            )
        for node, predecessors in entries.items():
            _answer(self._native.add, node, *_predecessors(predecessors))

    def add(self, node: object, *predecessors: object) -> NoneClass:
        _answer(past(self._native).add, node, *predecessors)
        return none

    def prepare(self) -> NoneClass:
        _answer(past(self._native).prepare)
        return none

    def is_active(self) -> Boolean:
        return to_boolean(_answer(past(self._native).is_active))

    def __bool__(self) -> bool:
        # Python's sorter is true while it is active, asked through the message.
        return bool(self.is_active())

    def done(self, *nodes: object) -> NoneClass:
        _answer(past(self._native).done, *nodes)
        return none

    def get_ready(self) -> Tuple:
        return Tuple(*_answer(past(self._native).get_ready))

    def static_order(self) -> StaticOrder:
        native = past(self._native).static_order()

        def walk() -> Iterator[Object]:
            # CPython's generator prepares the graph on its first step, so a
            # cycle is found when the walk starts, not when it is asked for.
            yield from _answer(list, native)

        return StaticOrder(walk())


@final
class Graphlib(Object, name="Graphlib"):
    """Python's `graphlib`, as a class: `Graphlib.TopologicalSorter(graph)`.

    Both names in Python 3.15's `graphlib.__all__`, as attributes.
    `tests/test_types/test_graphlib.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    TopologicalSorter = TopologicalSorter
    CycleError = CycleError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Graphlib has no instances — send its names to the class, "
            'as in Graphlib.TopologicalSorter({"b": ["a"]})'
        )
