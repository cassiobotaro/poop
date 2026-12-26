"""Settings a native object keeps, and Python lets a class body write.

`FTP.port`, `TarFile.dereference` and `StreamRequestHandler.timeout` are
attributes Python reads off `self`, with the default on the class: a program
assigns one, or writes it in the body of a class of its own
(`doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md`).
"""

from typing import TYPE_CHECKING, Any

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types._descriptor import message
from poop.types._hooked import begun
from poop.types._sentinel import MISSING
from poop.types._unequal import programs_own

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


class Setting(property):
    """An attribute of the native object a program reads and assigns.

    Python keeps the default on the class and what a program assigns on the
    object, so a class body may write another default. `default` is the
    class's own, and `MISSING` for one Python has only on an object.
    """

    def __init__(
        self,
        name: str,
        crossing: Callable[[object, str], object],
        default: object = MISSING,
        read: Callable[[object], object] = to_poop,
    ) -> None:
        def get(poop: Any) -> object:  # noqa: ANN401 — a mirror of any module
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


def written(cls: type) -> dict[str, object]:
    """The settings the program's class writes in its body, as Python's values."""
    return {
        name: setting.crossing(setting.default, name)
        for name, setting in _settings_of(cls).items()
        if programs_own(cls, name) and setting.default is not MISSING
    }


def opened(
    poop: Any,  # noqa: ANN401 — a mirror of any module
    native_class: type,
    hooks: Mapping[str, Callable[..., object]],
) -> Callable[..., None]:
    """The constructor of `poop`'s native session, which `poop` already holds.

    Python's constructor connects and may log in, so an override runs before it
    ends, and what it sends `super()` needs the native one.
    """
    body = written(type(poop))
    # Under the hooks, which `past` looks beyond.
    settled: Any = (
        type(native_class.__name__, (native_class,), body) if body else native_class
    )
    return begun(poop, settled, hooks)
