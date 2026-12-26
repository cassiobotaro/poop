"""Native objects that send a program's object the messages its class overrides.

A mirror hands the work to a native object, which sends messages to itself as
Python's does. The ones a program overrides have to reach the program's object
instead (`doc/adr/0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md`).
"""

import copy
from typing import TYPE_CHECKING, Any, cast

from poop.types._unequal import programs_own

# circular: _bridge imports the types this module's users are among
lazy from poop.types._bridge import to_poop, to_python

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    type Hook = Callable[..., object] | property


def hooked[T](
    native_class: type[T],
    poop: object,
    hooks: Mapping[str, Hook],
    own: Mapping[str, Hook] | None = None,
) -> type[T]:
    """`native_class`, sending `poop` the messages its class overrides.

    Each hook is handed `poop` and what the native object sent, and answers what
    the native one takes. A class that overrides none is left as it is. `own`
    are the hooks any class of the program's has, overriding or not: how the
    native object makes another of its kind, which has to be `poop`'s kind.
    """

    def sent(hook: Hook) -> Hook:
        if isinstance(hook, property):
            read = cast("Callable[[object], object]", hook.fget)
            return property(lambda _native: read(poop), hook.fset)
        return lambda _native, *args, **kwargs: hook(poop, *args, **kwargs)

    kind = type(poop)
    asked = {name: hook for name, hook in hooks.items() if programs_own(kind, name)} | (
        dict(own) if own and kind.__module__ == "__main__" else {}
    )
    if not asked:
        return native_class

    def deeply(native: Any, memo: dict[int, object]) -> object:  # noqa: ANN401 — the native object
        # Copied for a copy of `poop`, which `copy` has made already, the new
        # one asks that. Copied by Python's own code, it still asks `poop`.
        reconstruct = cast("Any", copy)._reconstruct
        twin = reconstruct(native, memo, *native.__reduce_ex__(4))
        if (other := memo.get(id(poop))) is not None:
            theirs = hooked(native_class, other, hooks, own)
            object.__setattr__(twin, "__class__", theirs)
        return twin

    built: Any = type(
        kind.__name__,
        (native_class,),
        {
            "__deepcopy__": deeply,
            **{name: sent(hook) for name, hook in asked.items()},
            "_hooked": poop,
        },
    )
    return built


def stands_for(native: object) -> Any:  # noqa: ANN401 — the program's object, of any class
    """The program's object `native` was built for, or `None` for a plain one."""
    return vars(type(native)).get("_hooked")


def crossing(
    name: str,
    seen: Callable[[Any], object] | None = None,
    sent: Callable[[Any], object] | None = None,
) -> Callable[..., object]:
    """The hook of a message whose arguments and answer cross as they are.

    `seen` turns a native value into what the program's override reads, and
    `sent` turns what it answers into the native one, where the module has types
    of its own that `to_poop` and `to_python` do not know.
    """

    def send(poop: object, *args: object, **kwargs: object) -> object:
        inward = seen or to_poop
        named = {key: inward(value) for key, value in kwargs.items()}
        answered = getattr(poop, name)(*map(inward, args), **named)
        return (sent or to_python)(answered)

    return send


def awaiting(
    name: str,
    seen: Callable[[Any], object] | None = None,
    sent: Callable[[Any], object] | None = None,
) -> Callable[..., object]:
    """`crossing` for a message whose answer is awaited."""
    ask = crossing(name, seen, lambda coroutine: coroutine)

    async def send(poop: object, *args: object, **kwargs: object) -> object:
        return (sent or to_python)(await cast("Any", ask(poop, *args, **kwargs)))

    return send


def read(name: str, sent: Callable[[Any], object] | None = None) -> property:
    """The hook of an attribute Python's own code reads from its object."""
    return property(lambda poop: (sent or to_python)(getattr(poop, name)))


def begun(
    poop: Any,  # noqa: ANN401 — a mirror of any module
    native_class: type,
    hooks: Mapping[str, Hook],
    own: Mapping[str, Hook] | None = None,
) -> Callable[..., None]:
    """The constructor of `poop`'s native object, which `poop` already holds.

    Python's constructor sends messages too, so an override runs before it
    ends, and what it sends `super()` needs the native one.
    """
    built: Any = native_class
    native: Any = hooked(native_class, poop, hooks, own)
    # Past a `__new__` of the hooks' own, which makes another object.
    poop._native = built.__new__(native)
    return poop._native.__init__


def past(native: object) -> Any:  # noqa: ANN401 — the native object, as `super()` sees it
    """`native` seen past the program's overrides.

    What a mirror's own message sends, so an override that sends `super()` the
    message is not sent it again.
    """
    kind: Any = type(native)
    return super(kind, native) if "_hooked" in vars(kind) else native


def copied[T](
    poop: T,
    native: Any,  # noqa: ANN401 — a copy the native object made of itself
    native_class: type,
    hooks: Mapping[str, Hook],
    own: Mapping[str, Hook] | None = None,
) -> T:
    """`native`, a copy of `poop`'s native object, as another of `poop`'s class.

    Python copies an object with its class, and the class of a hooked one asks
    the object it was built for.
    """
    twin: Any = object.__new__(type(poop))
    if hasattr(poop, "__dict__"):
        vars(twin).update(vars(poop))
    object.__setattr__(native, "__class__", hooked(native_class, twin, hooks, own))
    twin._native = native
    return twin
