"""Sessions whose native half sends itself what a program's class overrides.

`smtplib`, `ftplib`, `poplib`, `imaplib` and `http.client` write a session as a
class that does its work by sending messages to itself: `send_message` asks for
`sendmail`, `cwd` for `voidcmd`, `request` for `putheader`. The mirror hands
that work to a native object, built here so those messages, and the settings a
class body writes, are the program's
(`doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md`).
"""

from typing import TYPE_CHECKING, Any, cast

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._descriptor import message
from poop.types._error_fields import RAISED, python_s
from poop.types._hooked import hooked
from poop.types._sentinel import MISSING
from poop.types._unequal import programs_own
from poop.types._unwrap import _is_absent
from poop.types.block import Block
from poop.types.urllib_request import _timeout

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping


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
    """The hooks of a session's messages, for `opened`.

    `read` are the errors whose `args` the native session looks into, as `cwd`
    does into a refusal's: an override's `super()` raises them as mirrors,
    which answer `args` as POOP values. The native one stands for the mirror
    until `_network.answer` raises the mirror again.
    """
    return {name: _asking(name, read) for name in names}


class Setting(property):
    """An attribute of the native session a program reads and assigns.

    Python keeps the default on the class and what a program assigns on the
    session, so a class body may write another default. `default` is the
    class's own, and `MISSING` for one Python has only on a session.
    """

    def __init__(
        self,
        name: str,
        crossing: Callable[[object, str], object],
        default: object = MISSING,
        read: Callable[[object], object] = to_poop,
    ) -> None:
        def get(poop: Any) -> object:  # noqa: ANN401 — a session of any module
            native = getattr(poop._native, name, MISSING)
            if native is MISSING:
                raise mirrors.AttributeError(name)
            return read(native)

        def put(poop: Any, value: object) -> None:  # noqa: ANN401 — as above
            setattr(poop._native, name, crossing(value, name))

        super().__init__(get, put)
        self.name = name
        self.crossing = crossing
        self.default = default
        self.on_the_class = default is not MISSING
        self.read = read

    def __get__(self, instance: object, owner: type | None = None) -> Any:  # noqa: ANN401 — a value of any kind
        if instance is not None:
            return super().__get__(instance, owner)
        # A plain property is what `PoopMeta` refuses to read off a class.
        return self.default if self.on_the_class else property(self.fget)


def _settings_of(cls: type) -> dict[str, Setting]:
    """Every setting `cls` answers, as the most derived class writes it.

    A value a program's class holds under a setting's name, from its body or
    assigned to it, is made a setting with that default: a plain value would
    stand in front of the session's own on every read.
    """
    found: dict[str, Setting] = {}
    for klass in reversed(cls.__mro__):
        for name, entry in list(vars(klass).items()):
            if isinstance(entry, Setting):
                found[name] = entry
            elif name in found and not isinstance(entry, property | message):
                known = found[name]
                found[name] = Setting(name, known.crossing, entry, known.read)
                type.__setattr__(klass, name, found[name])
    return found


def opened(
    poop: Any,  # noqa: ANN401 — a session of any module
    native_class: type,
    hooks: Mapping[str, Callable[..., object]],
) -> Callable[..., None]:
    """The constructor of `poop`'s native session, which `poop` already holds.

    Python's constructor connects and may log in, so an override runs before it
    ends, and what it sends `super()` needs the native one.
    """
    cls = type(poop)
    written = {
        name: setting.crossing(setting.default, name)
        for name, setting in _settings_of(cls).items()
        if programs_own(cls, name) and setting.default is not MISSING
    }
    # Under the hooks, which `past` looks beyond.
    settled: Any = (
        type(native_class.__name__, (native_class,), written)
        if written
        else native_class
    )
    native = hooked(settled, poop, hooks)
    poop._native = native.__new__(native)
    return poop._native.__init__


def a_truth(value: object, _name: str) -> bool:
    return bool(to_python(value))


def a_limit(value: object, name: str) -> object:
    """A timeout: `None` waits for as long as it takes, as in Python."""
    return None if _is_absent(value) else _timeout(value, name)


def seconds(native: object) -> object:
    """A session's timeout, `None` for the one `socket` would use."""
    return to_poop(native if isinstance(native, int | float) else None)
