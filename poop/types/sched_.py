"""`Sched`, the injected class that mirrors Python's `sched` module.

Built as `Graphlib` is
(`doc/adr/0180-sched-is-an-injected-class-mirroring-the-sched-module.md`):
the module's `scheduler` and its `Event` are attributes of the class. A
`scheduler` wraps the native one, so the queue, its order and `run`'s loop are
CPython's. An event's action is the program's block, called with the POOP
values it was given; the clock and the delay are blocks too, `Time.monotonic`
and `Time.sleep` unless the program passes its own.
"""

import sched
from typing import TYPE_CHECKING, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, an_int
from poop.types._bridge import to_poop
from poop.types._conversion import seconds_of
from poop.types._hooked import begun, crossing, past
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.block import Block
from poop.types.boolean import to_boolean
from poop.types.dict import Dict
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.time_ import monotonic, sleep
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.float import Float
    from poop.types.int import Int
    from poop.types.none import NoneClass


def _number(value: object, selector: str, role: str) -> int | float:
    """The native number behind `value`, or a refusal naming the message.

    `sched` compares times and priorities with `<` and adds a delay to the
    clock's answer, so a POOP number crosses as its native: an `Int` and a raw
    `int` are not ordered against each other.
    """
    raw = seconds_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a number, got {article(type(value).__name__)}"
    )


def _arguments(value: object, selector: str) -> tuple[object, ...]:
    return tuple(a_collection(value, selector))


def _keywords(value: object, selector: str) -> dict[str, object]:
    # The keys become parameter names of the action, so each is a `str`; the
    # values reach the block as the POOP objects the program gave.
    if _is_absent(value):
        return {}
    entries = entries_of(value)
    if entries is None:
        raise mirrors.TypeError(
            f"#{selector}'s kwargs must be a dict, got {article(type(value).__name__)}"
        )
    keywords: dict[str, object] = {}
    for key, item in entries.items():
        if not isinstance(key, Str):
            raise mirrors.TypeError(
                f"#{selector}'s kwargs must name parameters with a str, "
                f"got {article(type(key).__name__)}"
            )
        keywords[key._value] = item
    return keywords


@final
class Event(Tuple, name="Event"):
    """A scheduled call: what `enter` and `enterabs` answer, and `cancel` takes.

    `sched.Event` is a named tuple of six fields, so it is a `tuple` here too,
    and every field is an attribute (ADR 114).
    """

    __slots__ = ("_native",)

    _native: sched.Event

    def __init__(  # noqa: PLR0913, PLR0917 — the named tuple's six fields
        self,
        time: object,
        priority: object,
        sequence: object,
        action: object,
        argument: object,
        kwargs: object,
    ) -> None:
        native = sched.Event(
            _number(time, "Event", "time"),
            _number(priority, "Event", "priority"),
            an_int(sequence, "Event", "sequence"),
            a_block(action, "Event", spelt="lambda: …"),
            _arguments(argument, "Event"),
            _keywords(kwargs, "Event"),
        )
        self._native = native
        Tuple.__init__(self, *Event._fields(native))

    @classmethod
    def _of(cls, native: sched.Event) -> Event:
        event = object.__new__(cls)
        event._native = native
        Tuple.__init__(event, *Event._fields(native))
        return event

    @staticmethod
    def _fields(native: sched.Event) -> tuple[Object, ...]:
        kwargs = Dict._wrapping({Str(k): v for k, v in native.kwargs.items()})
        return cast(
            "tuple[Object, ...]",
            (
                to_poop(native.time),
                to_poop(native.priority),
                to_poop(native.sequence),
                native.action,
                Tuple(*native.argument),
                kwargs,
            ),
        )

    @property
    def time(self) -> object:
        return self._items[0]

    @property
    def priority(self) -> object:
        return self._items[1]

    @property
    def sequence(self) -> object:
        return self._items[2]

    @property
    def action(self) -> object:
        return self._items[3]

    @property
    def argument(self) -> object:
        return self._items[4]

    @property
    def kwargs(self) -> object:
        return self._items[5]

    def __str__(self) -> str:
        names = ("time", "priority", "sequence", "action", "argument", "kwargs")
        fields = ", ".join(
            f"{name}={item!r}" for name, item in zip(names, self._items, strict=True)
        )
        return f"Sched.Event({fields})"

    def __repr__(self) -> str:
        return str(self)


def _native_event(event: object) -> sched.Event:
    if isinstance(event, Event):
        return event._native
    raise mirrors.TypeError(
        f"#enterabs must answer an event, got {article(type(event).__name__)}"
    )


# `enter` is `enterabs` after a delay, counted from now.
_HOOKS = {"enterabs": crossing("enterabs", sent=_native_event)}


@final
class Scheduler(Object, name="scheduler"):
    """A queue of calls, run in time order: `Sched.scheduler()`.

    The clock is `Time.monotonic` and the delay `Time.sleep` unless the
    program passes blocks of its own, as Python's takes functions: a clock
    that a program advances itself runs the queue without waiting.
    """

    __slots__ = ("__weakref__", "_delayfunc", "_native", "_timefunc")

    def __init__(self, timefunc: object = None, delayfunc: object = None) -> None:
        self._timefunc: Callable[..., object] = (
            Block(monotonic)
            if _is_absent(timefunc)
            else a_block(timefunc, "scheduler", "a clock", spelt="lambda: …")
        )
        self._delayfunc: Callable[..., object] = (
            Block(sleep)
            if _is_absent(delayfunc)
            else a_block(delayfunc, "scheduler", "a delay", param="seconds")
        )
        begun(self, sched.scheduler, _HOOKS)(self._now, self._wait)

    def _now(self) -> int | float:
        return _number(self._timefunc(), "scheduler", "clock")

    def _wait(self, seconds: float) -> None:
        self._delayfunc(to_poop(seconds))

    @property
    def timefunc(self) -> object:
        return self._timefunc

    @property
    def delayfunc(self) -> object:
        return self._delayfunc

    def enterabs(
        self,
        time: object,
        priority: object,
        action: object,
        argument: object = (),
        kwargs: object = None,
    ) -> Event:
        native = past(self._native).enterabs(
            _number(time, "enterabs", "time"),
            _number(priority, "enterabs", "priority"),
            a_block(action, "enterabs", spelt="lambda: …"),
            _arguments(argument, "enterabs"),
            _keywords(kwargs, "enterabs"),
        )
        return Event._of(native)

    def enter(
        self,
        delay: object,
        priority: object,
        action: object,
        argument: object = (),
        kwargs: object = None,
    ) -> Event:
        native = past(self._native).enter(
            _number(delay, "enter", "delay"),
            _number(priority, "enter", "priority"),
            a_block(action, "enter", spelt="lambda: …"),
            _arguments(argument, "enter"),
            _keywords(kwargs, "enter"),
        )
        return Event._of(native)

    def cancel(self, event: object) -> NoneClass:
        if not isinstance(event, Event):
            raise mirrors.TypeError(
                f"#cancel expects an event, got {article(type(event).__name__)}"
            )
        try:
            self._native.cancel(event._native)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError("#cancel's event is not in the queue") from None
        return none

    def empty(self) -> Boolean:
        return to_boolean(self._native.empty())

    def run(self, blocking: object = True) -> Int | Float | NoneClass:
        # Without blocking, `run` answers how long until the next event is
        # due, or none once the queue is empty.
        left = self._native.run(blocking=bool(_faithful(blocking)))
        return none if left is None else to_poop(left)

    @property
    def queue(self) -> List:
        return List(*(Event._of(native) for native in self._native.queue))


@final
class Sched(Object, name="Sched"):
    """Python's `sched`, as a class: `Sched.scheduler()`.

    `scheduler`, the one name in Python 3.15's `sched.__all__`, and `Event`,
    the type of what it answers, as attributes.
    `tests/test_types/test_sched.py` holds the class to them, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    scheduler = Scheduler
    Event = Event

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Sched has no instances — send its names to the class, "
            "as in Sched.scheduler()"
        )
