"""`Sys`, the injected class that mirrors Python's `sys` module.

What a program reads of its run: `argv`, the three standard streams, `exit`,
the interpreter's version and the limits of its numbers
(`doc/adr/0254-sys-mirrors-what-a-program-reads-of-its-run.md`). The names
that hand a program the interpreter's own machinery, `modules`, `path`,
`settrace`, `getrefcount`, `_getframe` and the rest, are left out, as
introspection is everywhere in POOP.

`argv` and the streams are read when they are sent, so a program sees the
`argv` it was run with and the stream a `Contextlib.redirect_stdout` put in
place. A stream is a `File` opened as text; assigning one, as
`Sys.stdout = Io.StringIO()`, puts it in place, as Python's assignment does.
"""

import sys
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._filelike import filelike
from poop.types._live import adopted, live
from poop.types._message import article
from poop.types._os_bridge import StructResult, struct_type
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.error import Error
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.meta import PoopMeta
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.none import NoneClass


_STREAMS = ("stdin", "stdout", "stderr")

# The struct sequences `sys` holds, each a tuple whose fields read by name.
_STRUCT_NAMES = (
    "version_info",
    "float_info",
    "int_info",
    "hash_info",
    "thread_info",
    "flags",
)
_STRUCTS: dict[str, type[StructResult]] = {
    name: struct_type(type(getattr(sys, name)), "sys") for name in _STRUCT_NAMES
}

# A stream's `File`, kept while `sys` holds the same native, so two reads of
# `Sys.stdout` answer one object, as in Python.
_wrapped: dict[str, tuple[object, Any]] = {}


def _stream(name: str) -> File | NoneClass:
    native = getattr(sys, name)
    if native is None:
        # The program was started with the stream closed, or let go of it.
        return none
    held = _wrapped.get(name)
    if held is not None and held[0] is native:
        return held[1]
    made = File._of(native, binary=False)
    _wrapped[name] = (native, made)
    return made


class _SysMeta(PoopMeta):
    """`Sys`'s class side: the names read when they are sent, and the streams' writes."""

    @property
    def argv(cls) -> List:  # noqa: N805 — a metaclass property
        return live(sys.argv)

    @property
    def orig_argv(cls) -> List:  # noqa: N805 — a metaclass property
        return live(sys.orig_argv)

    @property
    def stdin(cls) -> File | NoneClass:  # noqa: N805 — a metaclass property
        return _stream("stdin")

    @property
    def stdout(cls) -> File | NoneClass:  # noqa: N805 — a metaclass property
        return _stream("stdout")

    @property
    def stderr(cls) -> File | NoneClass:  # noqa: N805 — a metaclass property
        return _stream("stderr")

    def __setattr__(cls, name: str, value: object) -> None:  # noqa: N805 — a metaclass method
        if name not in _STREAMS:
            super().__setattr__(name, value)
            return
        if _is_absent(value):
            # What is printed goes nowhere, as in Python.
            setattr(sys, name, None)
            return
        native = filelike(value, "read" if name == "stdin" else "write")
        if isinstance(value, File) and not value._binary:
            native = value._file
        if native is None:
            raise mirrors.TypeError(
                f"Sys.{name} must be a file opened as text, "
                f"got {article(type(value).__name__)}"
            )
        setattr(sys, name, native)
        _wrapped[name] = (native, value)

    def _patched(cls, name: str, value: object) -> None:  # noqa: N805 — a metaclass method
        """What `Unittest.mock.patch` writes: `argv` too, which it puts back."""
        if name != "argv":
            setattr(cls, name, value)
            return
        if not isinstance(value, List):
            raise mirrors.TypeError(
                f"Sys.argv must be a list, got {article(type(value).__name__)}"
            )
        sys.argv = adopted(value)


@final
class Sys(Object, metaclass=_SysMeta, name="Sys"):
    """Python's `sys`, as a class: `Sys.argv`, `Sys.stderr`, `Sys.exit(1)`.

    `tests/test_types/test_sys.py` holds the class to the names it mirrors.
    """

    __slots__ = ()

    platform = Str(sys.platform)
    version = Str(sys.version)
    hexversion = Int(sys.hexversion)
    api_version = Int(sys.api_version)
    abiflags = Str(sys.abiflags)
    byteorder = Str(sys.byteorder)
    maxsize = Int(sys.maxsize)
    maxunicode = Int(sys.maxunicode)
    float_repr_style = Str(sys.float_repr_style)
    copyright = Str(sys.copyright)
    executable = Str(sys.executable)
    prefix = Str(sys.prefix)
    base_prefix = Str(sys.base_prefix)
    exec_prefix = Str(sys.exec_prefix)
    base_exec_prefix = Str(sys.base_exec_prefix)
    platlibdir = Str(sys.platlibdir)
    builtin_module_names = Tuple(*(Str(n) for n in sys.builtin_module_names))
    stdlib_module_names = to_poop(sys.stdlib_module_names)
    warnoptions = List(*(Str(o) for o in sys.warnoptions))
    version_info = _STRUCTS["version_info"]._of(sys.version_info)
    float_info = _STRUCTS["float_info"]._of(sys.float_info)
    int_info = _STRUCTS["int_info"]._of(sys.int_info)
    hash_info = _STRUCTS["hash_info"]._of(sys.hash_info)
    thread_info = _STRUCTS["thread_info"]._of(sys.thread_info)
    flags = _STRUCTS["flags"]._of(sys.flags)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Sys has no instances — send its functions to the class, "
            'as in Sys.stderr.write("oops\\n")'
        )

    @staticmethod
    def exit(status: object = None, /) -> Never:
        """Raise `SystemExit` with `status`, as Python's `sys.exit` does."""
        raise mirrors.SystemExit(to_python(status))

    @staticmethod
    def exception() -> object:
        """The exception being handled, or none, as `sys.exception()` answers."""
        handled = sys.exception()
        return none if handled is None else Error(handled)

    @staticmethod
    def getdefaultencoding() -> Str:
        return Str(sys.getdefaultencoding())

    @staticmethod
    def getfilesystemencoding() -> Str:
        return Str(sys.getfilesystemencoding())

    @staticmethod
    def getfilesystemencodeerrors() -> Str:
        return Str(sys.getfilesystemencodeerrors())

    @staticmethod
    def get_int_max_str_digits() -> Int:
        return Int(sys.get_int_max_str_digits())

    @staticmethod
    def set_int_max_str_digits(maxdigits: object) -> NoneClass:
        digits = an_int(maxdigits, "set_int_max_str_digits", "maxdigits")
        try:
            sys.set_int_max_str_digits(digits)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None
        return none

    @staticmethod
    def is_finalizing() -> object:
        return to_poop(sys.is_finalizing())
