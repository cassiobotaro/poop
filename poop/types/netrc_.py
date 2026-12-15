"""`Netrc`, the injected class that mirrors Python's `netrc` module.

Built as `Filecmp` is
(`doc/adr/0182-netrc-is-an-injected-class-mirroring-the-netrc-module.md`):
`netrc` is a POOP type reached through the class, whose `hosts` and `macros`
are attributes, and `NetrcParseError` is the mirror `except_` catches. A file
is a `str` or a `Path`, and the disk is reached with no sandbox (ADR 111).
"""

import netrc as _netrc
from types import SimpleNamespace
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._message import article
from poop.types._network import copied, field
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.dict import Dict
from poop.types.exceptions import module_mirror
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import a_segment
from poop.types.path_ import answer as on_disk
from poop.types.string import Str

if TYPE_CHECKING:
    import pathlib


NetrcParseError = module_mirror(
    _netrc.NetrcParseError,
    "Exception",
    {
        "msg": field("msg"),
        "filename": field("filename"),
        "lineno": field("lineno"),
        # `netrc`'s own sentence, which names the file and the line:
        # `bad toplevel token 'x' (creds, line 1)`.
        "__str__": _netrc.NetrcParseError.__str__,
    },
)


def _parsed(file: str | pathlib.PurePath | None) -> _netrc.netrc:
    try:
        return on_disk(_netrc.netrc, file)
    except _netrc.NetrcParseError as exc:
        reraise_programs_own(exc)
        raise copied(NetrcParseError, exc) from None


def _a_dict(value: object, role: str) -> Dict:
    if isinstance(value, Dict):
        return value
    raise mirrors.TypeError(
        f"netrc's {role} must be a dict, got {article(type(value).__name__)}"
    )


@final
class netrc(Object, name="netrc"):  # noqa: N801 — netrc's own name
    """A `.netrc` file, read: `Netrc.netrc("creds")`.

    `hosts` maps a machine to its `(login, account, password)` tuple and
    `macros` a macro's name to its lines, as Python's do; both are `dict`s the
    program may change, and `authenticators` reads `hosts` as it stands.
    """

    __slots__ = ("_hosts", "_macros")

    _hosts: Dict
    _macros: Dict

    def __init__(self, file: object = None) -> None:
        native = _parsed(None if _is_absent(file) else a_segment(file, "netrc"))
        self._hosts = to_poop(native.hosts)
        self._macros = to_poop(native.macros)

    @property
    def hosts(self) -> Dict:
        return self._hosts

    @hosts.setter
    def hosts(self, value: object) -> None:
        self._hosts = _a_dict(value, "hosts")

    @property
    def macros(self) -> Dict:
        return self._macros

    @macros.setter
    def macros(self, value: object) -> None:
        self._macros = _a_dict(value, "macros")

    def authenticators(self, host: object) -> Object:
        raw = _faithful(host)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                "#authenticators's host must be a str, "
                f"got {article(type(host).__name__)}"
            )
        for name in (Str(raw), Str("default")):
            if name in self._hosts:
                return self._hosts.at(name)
        return none

    def __str__(self) -> str:
        """The entries in a `.netrc` file's own format, as Python's `repr` writes them."""
        return _netrc.netrc.__repr__(
            SimpleNamespace(
                hosts=to_python(self._hosts), macros=to_python(self._macros)
            )
        )


@final
class Netrc(Object, name="Netrc"):
    """Python's `netrc`, as a class: `Netrc.netrc("creds")`.

    Every name in Python 3.15's `netrc.__all__`.
    `tests/test_types/test_netrc.py` holds the class to it, so a name a later
    Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    netrc = netrc
    NetrcParseError = NetrcParseError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Netrc has no instances — send its functions to the class, "
            'as in Netrc.netrc().authenticators("example.com")'
        )
