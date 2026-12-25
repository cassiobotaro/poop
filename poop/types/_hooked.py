"""Native objects that send a program's object the messages its class overrides.

A mirror hands the work to a native object, which sends messages to itself as
Python's does. The ones a program overrides have to reach the program's object
instead (`doc/adr/0317-what-a-mirror-s-object-sends-itself-reaches-the-override.md`).
"""

from typing import TYPE_CHECKING, Any

from poop.types._unequal import programs_own

# circular: _bridge imports the types this module's users are among
lazy from poop.types._bridge import to_poop, to_python

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


def hooked[T](
    native_class: type[T], poop: object, hooks: Mapping[str, Callable[..., object]]
) -> type[T]:
    """`native_class`, sending `poop` the messages its class overrides.

    Each hook is handed `poop` and what the native object sent, and answers what
    the native one takes. A class that overrides none is left as it is.
    """

    def sent(hook: Callable[..., object]) -> Callable[..., object]:
        return lambda _native, *args, **kwargs: hook(poop, *args, **kwargs)

    written = {
        name: sent(hook)
        for name, hook in hooks.items()
        if programs_own(type(poop), name)
    }
    if not written:
        return native_class
    built: Any = type(
        native_class.__name__, (native_class,), {**written, "_hooked": True}
    )
    return built


def crossing(name: str) -> Callable[..., object]:
    """The hook of a message whose arguments and answer cross as they are."""

    def send(poop: object, *args: object, **kwargs: object) -> object:
        named = {key: to_poop(value) for key, value in kwargs.items()}
        return to_python(getattr(poop, name)(*map(to_poop, args), **named))

    return send


def past(native: object) -> Any:  # noqa: ANN401 — the native object, as `super()` sees it
    """`native` seen past the program's overrides.

    What a mirror's own message sends, so an override that sends `super()` the
    message is not sent it again.
    """
    kind: Any = type(native)
    return super(kind, native) if "_hooked" in vars(kind) else native
