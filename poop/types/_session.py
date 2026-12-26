"""Sessions whose native half sends itself what a program's class overrides.

`smtplib`, `ftplib`, `poplib`, `imaplib` and `http.client` write a session as a
class that does its work by sending messages to itself: `send_message` asks for
`sendmail`, `cwd` for `voidcmd`, `request` for `putheader`. The mirror hands
that work to a native object, which `_settings.opened` builds so those messages,
and the settings a class body writes, are the program's
(`doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md`).
"""

from typing import TYPE_CHECKING, Any, cast

from poop.types._bridge import to_poop, to_python
from poop.types._error_fields import RAISED, python_s
from poop.types._unwrap import _is_absent
from poop.types.block import Block
from poop.types.urllib_request import _timeout

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable


def _seen(native: object) -> object:
    """What a native session sends itself, as the program's override reads it.

    A callback, such as the one `dir` hands `retrlines`, is a block over POOP
    values, which the override may hand on to `super()`.
    """
    if callable(native):
        return Block(lambda *args: to_poop(native(*map(to_python, args))))
    return to_poop(native)


def _asking(name: str, read: tuple[type[Exception], ...]) -> Callable[..., object]:
    def send(poop: object, *args: object, **kwargs: object) -> object:
        named = {key: _seen(value) for key, value in kwargs.items()}
        try:
            return to_python(getattr(poop, name)(*map(_seen, args), **named))
        except read as exc:
            twin = python_s(cast("Any", type(exc))._native, exc)
            # One the program built keeps the values it was built from.
            twin.args = tuple(map(to_python, twin.args))
            vars(twin)[RAISED] = exc
            raise twin from None

    return send


def asking(
    names: Iterable[str], read: tuple[type[Exception], ...] = ()
) -> dict[str, Callable[..., object]]:
    """The hooks of a session's messages, for `_settings.opened`.

    `read` are the errors whose `args` the native session looks into, as `cwd`
    does into a refusal's: an override's `super()` raises them as mirrors,
    which answer `args` as POOP values. The native one stands for the mirror
    until `_network.answer` raises the mirror again.
    """
    return {name: _asking(name, read) for name in names}


def a_truth(value: object, _name: str) -> bool:
    return bool(to_python(value))


def a_limit(value: object, name: str) -> object:
    """A timeout: `None` waits for as long as it takes, as in Python."""
    return None if _is_absent(value) else _timeout(value, name)


def seconds(native: object) -> object:
    """A session's timeout, `None` for the one `socket` would use."""
    return to_poop(native if isinstance(native, int | float) else None)
