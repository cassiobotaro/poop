"""`Platform`, the injected class that mirrors Python's `platform` module.

Built as `Math` is
(`doc/adr/0186-platform-is-an-injected-class-mirroring-the-platform-module.md`):
the module's queries about the machine and the running Python are messages of
the class, under `platform`'s names and with `platform`'s parameters. Each
answers POOP values: a `str`, a `tuple`, a named tuple for `uname` and a
`dict` for `freedesktop_os_release`.
"""

import platform
import sys
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.base64_ import _flag
from poop.types.named_tuple import namedtuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk
from poop.types.string import Str

if TYPE_CHECKING:
    import pathlib

    from poop.types.boolean import Boolean
    from poop.types.dict import Dict
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple

    type Flag = Boolean | bool

# What `uname` answers. Python's `uname_result` unpacks into six values, the
# processor last, though its repr shows five; here the six are all fields.
_Uname = namedtuple(
    Str("uname_result"), Str("system node release version machine processor")
)


def _executable(value: object, selector: str) -> str | pathlib.PurePath | None:
    value = pathed(value)
    if _is_absent(value):
        return None
    if isinstance(value, PurePath):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s executable must be a str or a path, "
        f"got {article(type(value).__name__)}"
    )


def _text(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


@final
class Platform(Object, name="Platform"):
    """Python's `platform`, as a class: `Platform.system()`.

    The queries every system answers, and `architecture` and `libc_ver`,
    which read a binary (ADR 226). `platform` has no `__all__`;
    `tests/test_types/test_platform.py` holds the class to the module's public
    names, so a name a later Python adds fails the suite instead of going
    unmirrored or unmentioned.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Platform has no instances — send its functions to the class, "
            "as in Platform.system()"
        )

    @staticmethod
    def system() -> Str:
        return Str(platform.system())

    @staticmethod
    def node() -> Str:
        return Str(platform.node())

    @staticmethod
    def release() -> Str:
        return Str(platform.release())

    @staticmethod
    def version() -> Str:
        return Str(platform.version())

    @staticmethod
    def machine() -> Str:
        return Str(platform.machine())

    @staticmethod
    def processor() -> Str:
        return Str(platform.processor())

    @staticmethod
    def uname() -> Tuple:
        return _Uname(*(Str(part) for part in platform.uname()))

    @staticmethod
    def platform(aliased: Flag = False, terse: Flag = False) -> Str:
        return Str(
            platform.platform(
                _flag(aliased, "platform", "aliased"),
                _flag(terse, "platform", "terse"),
            )
        )

    @staticmethod
    def python_version() -> Str:
        return Str(platform.python_version())

    @staticmethod
    def python_version_tuple() -> Tuple:
        return to_poop(platform.python_version_tuple())

    @staticmethod
    def python_implementation() -> Str:
        return Str(platform.python_implementation())

    @staticmethod
    def python_compiler() -> Str:
        return Str(platform.python_compiler())

    @staticmethod
    def python_build() -> Tuple:
        return to_poop(platform.python_build())

    @staticmethod
    def python_branch() -> Str:
        return Str(platform.python_branch())

    @staticmethod
    def python_revision() -> Str:
        return Str(platform.python_revision())

    @staticmethod
    def freedesktop_os_release() -> Dict:
        # `platform` caches the dict it read and answers that one object;
        # `to_poop` copies it, so a program that changes its answer leaves
        # the next one whole.
        return to_poop(on_disk(platform.freedesktop_os_release))

    @staticmethod
    def invalidate_caches() -> NoneClass:
        platform.invalidate_caches()
        return none

    @staticmethod
    def architecture(
        executable: object = None, bits: object = "", linkage: object = ""
    ) -> Tuple:
        """`(bits, linkage)` of a binary, the running interpreter's by default.

        `platform` runs the `file` program on it, and falls back on the
        interpreter's own pointer size when `file` cannot say.
        """
        target = _executable(executable, "architecture")
        return to_poop(
            on_disk(
                platform.architecture,
                sys.executable if target is None else target,
                _text(bits, "architecture", "bits"),
                _text(linkage, "architecture", "linkage"),
            )
        )

    @staticmethod
    def libc_ver(
        executable: object = None,
        lib: object = "",
        version: object = "",
        chunksize: object = 16384,
    ) -> Tuple:
        """`(lib, version)` of the C library a binary links, the interpreter's by default."""
        raw = _faithful(chunksize)
        if not isinstance(raw, int) or isinstance(raw, bool):
            raise mirrors.TypeError(
                "#libc_ver's chunksize must be an int, "
                f"got {article(type(chunksize).__name__)}"
            )
        return to_poop(
            on_disk(
                platform.libc_ver,
                _executable(executable, "libc_ver"),
                _text(lib, "libc_ver", "lib"),
                _text(version, "libc_ver", "version"),
                raw,
            )
        )
