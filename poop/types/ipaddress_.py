"""`Ipaddress`, the injected class that mirrors Python's `ipaddress` module.

Built as `Uuid` is
(`doc/adr/0178-ipaddress-is-an-injected-class-mirroring-the-ipaddress-module.md`):
its functions and classes are messages and attributes of the class, under
`ipaddress`'s names and with `ipaddress`'s parameters. What they answer are
POOP's six address, network and interface types, each wrapping Python's own,
so every attribute answers what Python's does. A network is a collection of
its addresses: it answers `do`, `map`, `includes` and `at`, as a `range` does.
"""

import ipaddress
import operator
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import counted_as
from poop.types._bridge import to_poop
from poop.types._hooked import crossing, hooked, past, read, stands_for
from poop.types._iterable_mixin import _IterableMixin
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.exceptions import PoopExcMeta, module_mirror, poop_class_of
from poop.types.int import Int
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from types import NotImplementedType

    from poop.types.none import NoneClass

    type Absent = NoneClass | None
    type Flag = Boolean | NoneClass | None

# Gradual on purpose: which of the six classes a native is, and so what its
# attributes answer, is known only when the program runs.
_Native = Any

AddressValueError = module_mirror(ipaddress.AddressValueError, "ValueError")
NetmaskValueError = module_mirror(ipaddress.NetmaskValueError, "ValueError")


def _answer[R](fn: Callable[..., R], *args: object, **kwargs: object) -> R:
    """`fn`'s answer, with a refusal of `ipaddress`'s raised as its mirror.

    `ipaddress`'s sentences name no construct POOP forbids (`'x' does not
    appear to be an IPv4 or IPv6 address`, `Expected 4 octets in '1.2.3'`),
    so they pass through unchanged (ADR 38).
    """
    try:
        return fn(*args, **kwargs)
    except (ValueError, TypeError, IndexError) as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        raise poop_class_of(exc)(str(exc)) from None


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _poop(native: object) -> object:
    """What one of `ipaddress`'s answers is in POOP."""
    wrapper = _WRAPPERS.get(type(native))
    if wrapper is not None:
        return wrapper._of(native)
    if isinstance(native, tuple):
        return Tuple(*(cast("Object", _poop(item)) for item in native))
    return to_poop(native)


def _walk(
    natives: Iterable[object], wrapped: Callable[[Any], object] = _poop
) -> Iterator[object]:
    # `subnets` and `address_exclude` are generators that refuse a wrong
    # argument at the first step, not at the call, so each step is guarded.
    walker = iter(natives)
    while True:
        try:
            native = next(walker)
        except StopIteration:
            return
        except (ValueError, TypeError) as exc:
            reraise_programs_own(exc)
            raise poop_class_of(exc)(str(exc)) from None
        yield wrapped(native)


def _address(value: object, selector: str, role: str = "address") -> object:
    """What `ipaddress` builds an address, a network or an interface from."""
    if isinstance(value, _IP):
        return value._value
    if isinstance(value, Tuple):
        return tuple(_address(item, selector, role) for item in value._items)
    raw = _faithful(value)
    if isinstance(raw, str | bytes) or (
        isinstance(raw, int) and not isinstance(raw, bool)
    ):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, an int, a bytes or a tuple, "
        f"got {_kind(value)}"
    )


def _ip(value: object, selector: str, role: str) -> _Native:
    if isinstance(value, _IP):
        return value._value
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be an address or a network, got {_kind(value)}"
    )


def _flag(value: object, selector: str, role: str, default: bool) -> bool:
    if _is_absent(value):
        return default
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(f"#{selector}'s {role} must be a bool, got {_kind(value)}")


def _count(value: object, selector: str, role: str) -> int:
    raw = _faithful(value)
    if isinstance(raw, int) and not isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be an int, got {_kind(value)}")


def _optional_count(value: object, selector: str, role: str) -> int | None:
    return None if _is_absent(value) else _count(value, selector, role)


def _read(name: str) -> property:
    """A read-only attribute answering what Python's attribute `name` does."""

    def get(self: _IP) -> object:
        # A network and an interface hold some as their own, where `past` does
        # not look.
        held = getattr(self._value, "__dict__", {})
        if name in held:
            return _poop(held[name])
        return _poop(_answer(getattr, past(self._value), name))

    get.__name__ = name
    return property(get)


# What `ipaddress` asks an address, a network or an interface for: its text,
# which `compressed` and `repr` give, what it is, and `subnets`.
_HOOKS = {
    name: read(name)
    for kind in (ipaddress.IPv4Interface, ipaddress.IPv6Interface)
    for name in dir(kind)
    if name.startswith(("is_", "with_")) or name in {"compressed", "exploded"}
} | {
    "__str__": str,
    "subnets": crossing("subnets", sent=lambda parts: [part._value for part in parts]),
}


class _IP(Object, name="object"):
    """What every address, network and interface answers alike."""

    __slots__ = (
        "__weakref__",
        "_value",
    )

    _value: _Native
    _native: ClassVar[type]

    def __init__(self, address: object) -> None:
        selector = type(self).__name__
        self._value = _answer(
            hooked(self._native, self, _HOOKS), _address(address, selector)
        )

    @classmethod
    def _of(cls, native: _Native) -> Self:
        made = object.__new__(cls)
        made._value = native
        return made

    def _same(self, native: _Native) -> object:
        """One more of its kind, which Python makes of the program's class."""
        if type(self).__module__ != "__main__":
            return _poop(native)
        if (own := stands_for(native)) is not None and own._value is native:
            return own
        kind = type(self)
        if isinstance(self, _Network):
            start = Int(int(native.network_address))
            return kind(Tuple(start, Int(native.prefixlen)))
        return kind(Int(int(native)))

    version = _read("version")
    max_prefixlen = _read("max_prefixlen")
    compressed = _read("compressed")
    exploded = _read("exploded")
    reverse_pointer = _read("reverse_pointer")
    is_multicast = _read("is_multicast")
    is_private = _read("is_private")
    is_global = _read("is_global")
    is_unspecified = _read("is_unspecified")
    is_reserved = _read("is_reserved")
    is_loopback = _read("is_loopback")
    is_link_local = _read("is_link_local")

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, _IP):
            return unequal(other)
        return to_boolean(self._value == other._value)

    def __hash__(self) -> int:
        return hash(self._value)

    def _order(
        self, other: object, op: Callable[[Any, Any], bool]
    ) -> Boolean | NotImplementedType:
        if not isinstance(other, _IP):
            return NotImplemented
        return to_boolean(_answer(op, self._value, other._value))

    def __lt__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.lt)

    def __le__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.le)

    def __gt__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.gt)

    def __ge__(self, other: object) -> Boolean | NotImplementedType:
        return self._order(other, operator.ge)

    def __str__(self) -> str:
        return past(self._value).__str__()

    def __repr__(self) -> str:
        return f"{type(self).__name__}({str(self)!r})"


class _Address(_IP, name="object"):
    """An address: `Ipaddress.ip_address("192.0.2.1")`.

    It adds and subtracts an `int`, as Python's does, and `int(a)` is its
    integer.
    """

    __slots__ = ()

    packed = _read("packed")

    def __int__(self) -> int:
        return int(self._value)

    def _shift(
        self, other: object, op: Callable[[Any, int], Any]
    ) -> object | NotImplementedType:
        raw = _faithful(other)
        if not isinstance(raw, int) or isinstance(raw, bool):
            return NotImplemented
        return self._same(_answer(op, self._value, raw))

    def __add__(self, other: object) -> object | NotImplementedType:
        return self._shift(other, operator.add)

    def __sub__(self, other: object) -> object | NotImplementedType:
        return self._shift(other, operator.sub)


class _V6(_IP, name="object"):
    """What an IPv6 address and an IPv6 interface answer beyond an IPv4 one."""

    __slots__ = ()

    is_site_local = _read("is_site_local")
    ipv4_mapped = _read("ipv4_mapped")
    sixtofour = _read("sixtofour")
    teredo = _read("teredo")
    scope_id = _read("scope_id")


class _Interface(_Address, name="object"):
    """An address on a network: `Ipaddress.ip_interface("192.0.2.5/24")`."""

    __slots__ = ()

    ip = _read("ip")
    network = _read("network")
    netmask = _read("netmask")
    hostmask = _read("hostmask")
    with_prefixlen = _read("with_prefixlen")
    with_netmask = _read("with_netmask")
    with_hostmask = _read("with_hostmask")


@final
class IPv4Address(_Address, name="IPv4Address"):
    """Python's `ipaddress.IPv4Address`: `Ipaddress.IPv4Address("192.0.2.1")`."""

    __slots__ = ()
    _native = ipaddress.IPv4Address

    ipv6_mapped = _read("ipv6_mapped")


@final
class IPv6Address(_V6, _Address, name="IPv6Address"):
    """Python's `ipaddress.IPv6Address`: `Ipaddress.IPv6Address("2001:db8::1")`."""

    __slots__ = ()
    _native = ipaddress.IPv6Address


@final
class IPv4Interface(_Interface, name="IPv4Interface"):
    """Python's `ipaddress.IPv4Interface`: `Ipaddress.IPv4Interface("192.0.2.5/24")`.

    Without `ipv6_mapped`: Python's maps the interface's text, prefix and
    all, and so raises `AddressValueError` on every interface.
    """

    __slots__ = ()
    _native = ipaddress.IPv4Interface


@final
class IPv6Interface(_V6, _Interface, name="IPv6Interface"):
    """Python's `ipaddress.IPv6Interface`: `Ipaddress.IPv6Interface("2001:db8::1/64")`."""

    __slots__ = ()
    _native = ipaddress.IPv6Interface


counted_as(IPv4Address, IPv4Interface)
counted_as(IPv6Address, IPv6Interface)


@final
class AddressIterator(_IteratorBase[Any], name="address_iterator"):
    """What `hosts`, `subnets`, `address_exclude`, `summarize_address_range`
    and `collapse_addresses` answer: their addresses or networks, one at a time.
    """

    __slots__ = ()


class _Network(_IterableMixin[Any], _IP, name="object"):
    """A network: `Ipaddress.ip_network("192.0.2.0/24")`.

    A collection of its addresses, as Python's is iterable: it answers `do`,
    `map` and the rest of the collection protocol, `includes(address)` where
    Python writes `address in network`, and `at(i)` where Python writes
    `network[i]`.
    """

    __slots__ = ()

    def __init__(self, address: object, strict: Flag = None) -> None:
        selector = type(self).__name__
        self._value = _answer(
            hooked(self._native, self, _HOOKS),
            _address(address, selector),
            strict=_flag(strict, selector, "strict", default=True),
        )

    network_address = _read("network_address")
    broadcast_address = _read("broadcast_address")
    netmask = _read("netmask")
    hostmask = _read("hostmask")
    prefixlen = _read("prefixlen")
    num_addresses = _read("num_addresses")
    with_prefixlen = _read("with_prefixlen")
    with_netmask = _read("with_netmask")
    with_hostmask = _read("with_hostmask")

    def __iter__(self) -> Iterator[Any]:
        return _walk(self._value)

    def __contains__(self, item: object) -> bool:
        return bool(self.includes(item))

    def includes(self, address: object) -> Boolean:
        return to_boolean(_ip(address, "includes", "address") in self._value)

    def at(self, index: Int) -> object:
        return _poop(
            _answer(operator.getitem, self._value, _count(index, "at", "index"))
        )

    def hosts(self) -> AddressIterator:
        return AddressIterator(_walk(self._value.hosts()))

    def overlaps(self, other: object) -> Boolean:
        return to_boolean(
            _answer(self._value.overlaps, _ip(other, "overlaps", "other"))
        )

    def address_exclude(self, other: object) -> AddressIterator:
        native = _ip(other, "address_exclude", "other")
        return AddressIterator(_walk(self._value.address_exclude(native), self._same))

    def compare_networks(self, other: object) -> Int:
        native = _ip(other, "compare_networks", "other")
        return Int(_answer(self._value.compare_networks, native))

    def subnets(
        self, prefixlen_diff: Int | None = None, new_prefix: Int | Absent = None
    ) -> AddressIterator:
        diff = (
            1
            if _is_absent(prefixlen_diff)
            else _count(prefixlen_diff, "subnets", "prefixlen_diff")
        )
        prefix = _optional_count(new_prefix, "subnets", "new_prefix")
        return AddressIterator(
            _walk(
                past(self._value).subnets(prefixlen_diff=diff, new_prefix=prefix),
                self._same,
            )
        )

    def supernet(
        self, prefixlen_diff: Int | None = None, new_prefix: Int | Absent = None
    ) -> object:
        diff = (
            1
            if _is_absent(prefixlen_diff)
            else _count(prefixlen_diff, "supernet", "prefixlen_diff")
        )
        prefix = _optional_count(new_prefix, "supernet", "new_prefix")
        return self._same(
            _answer(self._value.supernet, prefixlen_diff=diff, new_prefix=prefix)
        )

    def subnet_of(self, other: object) -> Boolean:
        return to_boolean(
            _answer(self._value.subnet_of, _ip(other, "subnet_of", "other"))
        )

    def supernet_of(self, other: object) -> Boolean:
        native = _ip(other, "supernet_of", "other")
        return to_boolean(_answer(self._value.supernet_of, native))


@final
class IPv4Network(_Network, name="IPv4Network"):
    """Python's `ipaddress.IPv4Network`: `Ipaddress.IPv4Network("192.0.2.0/24")`."""

    __slots__ = ()
    _native = ipaddress.IPv4Network


@final
class IPv6Network(_Network, name="IPv6Network"):
    """Python's `ipaddress.IPv6Network`: `Ipaddress.IPv6Network("2001:db8::/32")`."""

    __slots__ = ()
    _native = ipaddress.IPv6Network

    is_site_local = _read("is_site_local")


_WRAPPERS: dict[type, type[_IP]] = {
    ipaddress.IPv4Address: IPv4Address,
    ipaddress.IPv6Address: IPv6Address,
    ipaddress.IPv4Network: IPv4Network,
    ipaddress.IPv6Network: IPv6Network,
    ipaddress.IPv4Interface: IPv4Interface,
    ipaddress.IPv6Interface: IPv6Interface,
}


def _addresses(value: object, selector: str) -> list[_Native]:
    if isinstance(value, Iterable) and not isinstance(value, (_IP, Str, Bytes)):
        return [_ip(item, selector, "addresses") for item in value]
    raise mirrors.TypeError(
        f"#{selector}'s addresses must be a collection of addresses or networks, "
        f"got {_kind(value)}"
    )


@final
class Ipaddress(Object, name="Ipaddress"):
    """Python's `ipaddress`, as a class: `Ipaddress.ip_address("192.0.2.1")`.

    Every public name of Python 3.15's `ipaddress`.
    `tests/test_types/test_ipaddress.py` holds the class to `dir(ipaddress)`,
    so a name a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    IPV4LENGTH = Int(ipaddress.IPV4LENGTH)
    IPV6LENGTH = Int(ipaddress.IPV6LENGTH)

    IPv4Address = IPv4Address
    IPv6Address = IPv6Address
    IPv4Network = IPv4Network
    IPv6Network = IPv6Network
    IPv4Interface = IPv4Interface
    IPv6Interface = IPv6Interface

    AddressValueError = AddressValueError
    NetmaskValueError = NetmaskValueError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Ipaddress has no instances — send its functions to the class, "
            'as in Ipaddress.ip_address("192.0.2.1")'
        )

    @staticmethod
    def ip_address(address: object) -> object:
        return _poop(_answer(ipaddress.ip_address, _address(address, "ip_address")))

    @staticmethod
    def ip_network(address: object, strict: Flag = None) -> object:
        return _poop(
            _answer(
                ipaddress.ip_network,
                _address(address, "ip_network"),
                strict=_flag(strict, "ip_network", "strict", default=True),
            )
        )

    @staticmethod
    def ip_interface(address: object) -> object:
        native = _address(address, "ip_interface")
        return _poop(_answer(ipaddress.ip_interface, native))

    @staticmethod
    def v4_int_to_packed(address: Int) -> Bytes:
        native = _count(address, "v4_int_to_packed", "address")
        return Bytes(_answer(ipaddress.v4_int_to_packed, native))

    @staticmethod
    def v6_int_to_packed(address: Int) -> Bytes:
        native = _count(address, "v6_int_to_packed", "address")
        return Bytes(_answer(ipaddress.v6_int_to_packed, native))

    @staticmethod
    def summarize_address_range(first: object, last: object) -> AddressIterator:
        natives = _answer(
            ipaddress.summarize_address_range,
            _ip(first, "summarize_address_range", "first"),
            _ip(last, "summarize_address_range", "last"),
        )
        return AddressIterator(_walk(natives))

    @staticmethod
    def collapse_addresses(addresses: object) -> AddressIterator:
        natives = _addresses(addresses, "collapse_addresses")
        return AddressIterator(_walk(ipaddress.collapse_addresses(natives)))

    @staticmethod
    def get_mixed_type_key(obj: object) -> object:
        native = _ip(obj, "get_mixed_type_key", "obj")
        return _poop(ipaddress.get_mixed_type_key(native))
