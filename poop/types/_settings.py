"""Settings a native object keeps, and Python lets a class body write.

`FTP.port`, `TarFile.dereference` and `StreamRequestHandler.timeout` are
attributes Python reads off `self`, with the default on the class: a program
assigns one, or writes it in the body of a class of its own
(`doc/adr/0332-a-session-sends-itself-what-a-program-s-class-overrides.md`).
"""

import weakref
from types import MemberDescriptorType
from typing import TYPE_CHECKING, Any, cast

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types._descriptor import message
from poop.types._error_fields import fields_of
from poop.types._hooked import begun, stands_for
from poop.types._message import is_computed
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

    def assigned(self, value: object) -> Setting:
        """This setting, once a program assigns its class another default.

        `PoopMeta` asks as the class is written to: a plain value would stand
        in front of what the session itself holds.
        """
        if isinstance(value, property | message):
            return cast("Setting", value)
        return Setting(self.name, self.crossing, value, self.read)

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
                found[name] = found[name].assigned(entry)
                type.__setattr__(klass, name, found[name])
    return found


class _Default:
    """What a native object reads for a setting it does not hold itself.

    Python reads it off the class each time, so a default the program assigns
    to its class reaches the sessions already open.
    """

    def __init__(self, cls: type, name: str, native_class: type) -> None:
        # Not held: `_SETTLED` lives as long as the class does, and no longer.
        self.cls = weakref.ref(cls)
        self.name = name
        self.native_class = native_class

    def __get__(self, native: object, _owner: type | None = None) -> object:
        cls = self.cls()
        if cls is None:
            return getattr(self.native_class, self.name)
        holder = next(k for k in cls.__mro__ if self.name in vars(k))
        setting = vars(holder)[self.name]
        if not isinstance(setting, Setting):
            # A method or a property the program wrote under the setting's name.
            poop = stands_for(native)
            answered = getattr(cls if poop is None else poop, self.name)
            return _settings_of(cls)[self.name].crossing(answered, self.name)
        if holder.__module__ == "__main__" and setting.default is not MISSING:
            return setting.crossing(setting.default, self.name)
        return getattr(self.native_class, self.name)


def written(cls: type) -> dict[str, object]:
    """The settings the program's class writes in its body, as Python's values."""
    return {
        name: setting.crossing(setting.default, name)
        for name, setting in _settings_of(cls).items()
        if programs_own(cls, name) and setting.default is not MISSING
    }


# The native classes built for each of a program's, built once: reading what a
# class writes costs more than making the object.
_SETTLED: weakref.WeakKeyDictionary[type, dict[type, type]] = (
    weakref.WeakKeyDictionary()
)


def settled(kind: type, native_class: type) -> Any:  # noqa: ANN401 — a class of any module's
    """`native_class` reading each setting that `kind`, a program's class, writes."""
    if kind.__module__ != "__main__":
        return native_class
    built = _SETTLED.setdefault(kind, {})
    if native_class not in built:
        defaults = {
            name: _Default(kind, name, native_class) for name in _settings_of(kind)
        }
        # `setdefault`: two threads may both have found nothing.
        built.setdefault(
            native_class, type(native_class.__name__, (native_class,), defaults)
        )
    return built[native_class]


def opened(
    poop: Any,  # noqa: ANN401 — a mirror of any module
    native_class: type,
    hooks: Mapping[str, Callable[..., object]],
) -> Callable[..., None]:
    """The constructor of `poop`'s native session, which `poop` already holds.

    Python's constructor connects and may log in, so an override runs before it
    ends, and what it sends `super()` needs the native one.
    """
    # Under the hooks, which `past` looks beyond.
    return begun(poop, settled(type(poop), native_class), hooks)


def _in_a_slot(native: object, name: str) -> bool:
    """Whether Python's object holds `name` in a slot, as a `TarInfo` does."""
    # A C type's member, as `socket.proto`, is no slot: nothing assigns it.
    slots = (vars(kind).get("__slots__", ()) for kind in type(native).__mro__)
    return any(name in held for held in slots) and hasattr(native, name)


class ClassValue(property):
    """A plain value a program's class holds under the name of an attribute.

    Python keeps `TextWrapper.width` on the object, where it stands in front of
    the class's, and `IPv4Address.version` on the class, where the program's
    stands in front of it. A mirror answers both through its class.
    """

    def __init__(self, held: Any, value: object) -> None:  # noqa: ANN401 — a property, or a slot
        super().__init__(self._read, self._write)
        self.held = held
        self.value = value
        self.name = ""

    def _read(self, poop: object) -> object:
        if self._on_the_object(poop):
            return self.held.__get__(poop)
        return getattr(poop, "__dict__", {}).get(self.name, self.value)

    def _write(self, poop: Any, value: object) -> None:  # noqa: ANN401 — a mirror of any module
        if getattr(self.held, "fset", self.held):
            self.held.__set__(poop, value)
        elif self._on_the_object(poop):
            raise mirrors.AttributeError(is_computed(type(poop).__name__, self.name))
        else:
            vars(poop)[self.name] = value

    def _on_the_object(self, poop: object) -> bool:
        """Whether the object holds the attribute itself, as Python's does."""
        if isinstance(self.held, MemberDescriptorType):
            try:
                self.held.__get__(poop)
            except AttributeError:
                return False
            return True
        slot = f"_{self.name}"
        if self.name in getattr(type(poop), "_kept_on_the_object", ()):
            return not hasattr(type(poop), slot) or hasattr(poop, slot)
        native = getattr(poop, "_native", None)
        if native is not None and not isinstance(native, type):
            return self.name in getattr(native, "__dict__", ()) or _in_a_slot(
                native, self.name
            )
        return self.name in fields_of(poop)

    def __set_name__(self, _owner: type, name: str) -> None:
        self.name = name

    def __get__(self, instance: object, owner: type | None = None) -> Any:  # noqa: ANN401 — a value of any kind
        return self.value if instance is None else super().__get__(instance, owner)
