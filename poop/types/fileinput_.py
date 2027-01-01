"""`Fileinput`, the injected class that mirrors Python's `fileinput` module.

The walk is Python's own: a `FileInput` holds a native one, which opens each
file in turn, falls back to `Sys.argv` and standard input, and puts standard
output in the file it rewrites `inplace`, where `#print` finds it
(`doc/adr/0351-fileinput-mirrors-python-s-fileinput-module.md`).
"""

import fileinput
import os
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, Never, Self, cast, final

from poop.types import mirrors
from poop.types._argument import a_text
from poop.types._bridge import to_poop
from poop.types._filelike import filelike
from poop.types._hooked import begun, crossing, past
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._network import a_str, an_optional_str, refuse_instances
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.block import _as_block
from poop.types.boolean import to_boolean
from poop.types.file import File
from poop.types.gzip_ import answer
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import a_file_name, a_segment
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.bytes import Bytes
    from poop.types.none import NoneClass


class _Named:
    """A file the program named, as Python opens it.

    Python reads the name as it opens the file, and hands `openhook` and
    `filename` the very object it was given, so the program's goes along.
    """

    __slots__ = ("_inplace", "poop")

    def __init__(self, poop: object, *, inplace: bool) -> None:
        self.poop = poop
        self._inplace = inplace

    def __fspath__(self) -> str | bytes:
        # Python adds the backup's suffix to the name, which a `bytes` refuses.
        named = a_segment if self._inplace else a_file_name
        return os.fspath(named(self.poop, "input"))


def _named(value: object, *, inplace: bool) -> object:
    raw = _faithful(value)
    # A `str` as itself, for Python to know `"-"`, and an `int` is a descriptor.
    return raw if isinstance(raw, str | int) else _Named(value, inplace=inplace)


def _files(value: object, *, inplace: bool) -> object:
    """`files` as Python's constructor takes it: a name, several, or `None`."""
    if _is_absent(value):
        return None
    if isinstance(_faithful(value), str) or hasattr(type(value), "__fspath__"):
        return (_named(value, inplace=inplace),)
    if not isinstance(value, Iterable):
        raise mirrors.TypeError(
            "#input's files must be a str, a path or a collection of them, "
            f"got {article(type(value).__name__)}"
        )
    names = tuple(_named(item, inplace=inplace) for item in value)
    # An empty `list` stands for standard input, and an iterator that yields
    # nothing for no file at all, as in Python.
    return names if hasattr(type(value), "__len__") else iter(names)


def _seen(name: object) -> object:
    """A name Python holds, as the program gave it."""
    return name.poop if isinstance(name, _Named) else to_poop(name)


def _hook(openhook: Callable[..., object]) -> Callable[..., object]:
    """`openhook`, called by Python and answering the file Python reads."""

    def opened(filename: object, mode: str, **kwargs: object) -> object:
        named = {key: to_poop(value) for key, value in kwargs.items()}
        file = openhook(_seen(filename), Str(mode), **named)
        if isinstance(file, File):
            return file._file
        if (own := filelike(file, "readline")) is not None:
            return own
        raise mirrors.TypeError(
            f"#input's openhook must answer a file, got {article(type(file).__name__)}"
        )

    return opened


# What a `FileInput` asks itself for as it goes from one file to the next.
_HOOKS = {name: crossing(name) for name in ("close", "lineno", "nextfile")}


class _Lines:
    """The lines ahead, asked for one at a time.

    Not a generator, which stays spent: standard input at its end may have
    lines again.
    """

    __slots__ = ("_native",)

    def __init__(self, native: fileinput.FileInput[Any]) -> None:
        self._native = native

    def __iter__(self) -> Self:
        return self

    def __next__(self) -> Any:  # noqa: ANN401 — a `str` or a `bytes`, as the mode says
        return to_poop(answer(past(self._native).__next__))


class FileInput(_IteratorBase[Any], name="FileInput", iterating="files"):
    """`Fileinput.FileInput(["a.txt", "b.txt"])`: the lines of every file, in turn."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: fileinput.FileInput[Any]

    def __init__(  # noqa: PLR0913 — Python's own parameters
        self,
        files: object = None,
        inplace: object = False,
        backup: object = "",
        *,
        mode: object = "r",
        openhook: object = None,
        encoding: object = None,
        errors: object = None,
    ) -> None:
        rewriting = bool(inplace)
        # Read before the native object is made: Python's closes itself as it
        # goes, which one that was never begun cannot.
        natives = (
            _files(files, inplace=rewriting),
            rewriting,
            a_text(backup, "input", "backup", ""),
        )
        # What is no block goes as it is, for Python to refuse.
        block: Any = _hook(openhook) if callable(openhook) else openhook
        named = {
            "mode": a_str(mode, "input", "mode"),
            "openhook": block or None,
            "encoding": an_optional_str(encoding, "input", "encoding"),
            "errors": an_optional_str(errors, "input", "errors"),
        }
        answer(begun(self, fileinput.FileInput, _HOOKS), *natives, **named)
        super().__init__(_Lines(self._native))

    def readline(self) -> Str | Bytes:
        parked: Any = self._buffered()
        if isinstance(parked, Object):
            return parked
        return to_poop(answer(past(self._native).readline))

    def nextfile(self) -> NoneClass:
        # A line `has_next` read ahead is of the file being left.
        self._buffered()
        answer(past(self._native).nextfile)
        return none

    def close(self) -> NoneClass:
        self._buffered()
        answer(past(self._native).close)
        return none

    def filename(self) -> object:
        return _seen(past(self._native).filename())

    def lineno(self) -> Int:
        return Int(past(self._native).lineno())

    def filelineno(self) -> Int:
        return Int(past(self._native).filelineno())

    def fileno(self) -> object:
        return to_poop(answer(past(self._native).fileno))

    def isfirstline(self) -> Boolean:
        return to_boolean(past(self._native).isfirstline())

    def isstdin(self) -> Boolean:
        return to_boolean(past(self._native).isstdin())

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()


def _opened(
    fn: Callable[..., Any], filename: object, mode: object, **kwargs: object
) -> File:
    raw_mode = a_str(mode, "openhook", "mode")
    raw = _faithful(filename)
    name = raw if isinstance(raw, int) else a_file_name(filename, "openhook")
    return File._of(answer(fn, name, raw_mode, **kwargs), binary="b" in raw_mode)


class _State:
    """The one `FileInput` the module's functions speak of, as Python keeps it."""

    __slots__ = ("active",)

    active: FileInput | None

    def __init__(self) -> None:
        self.active = None

    def running(self) -> FileInput:
        if self.active is None:
            raise mirrors.RuntimeError(
                "no input is active — start one with Fileinput.input"
            )
        return self.active


_state = _State()


@final
class Fileinput(Object, name="Fileinput"):
    """Python's `fileinput`, as a class: `Fileinput.input("notes.txt")`.

    Every name in Python 3.15's `fileinput.__all__`.
    `tests/test_types/test_fileinput.py` holds the class to it.
    """

    __slots__ = ()

    FileInput = FileInput

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Fileinput", 'Fileinput.input("notes.txt")')

    @staticmethod
    def input(  # noqa: PLR0913 — Python's own parameters
        files: object = None,
        inplace: object = False,
        backup: object = "",
        *,
        mode: object = "r",
        openhook: object = None,
        encoding: object = None,
        errors: object = None,
    ) -> FileInput:
        held: Any = _state.active
        if held is not None and held._native._file:
            raise mirrors.RuntimeError(
                "an input is already active — end it with Fileinput.close"
            )
        _state.active = FileInput(
            files,
            inplace,
            backup,
            mode=mode,
            openhook=openhook,
            encoding=encoding,
            errors=errors,
        )
        return _state.active

    @staticmethod
    def close() -> NoneClass:
        held, _state.active = _state.active, None
        return none if held is None else held.close()

    @staticmethod
    def nextfile() -> NoneClass:
        return _state.running().nextfile()

    @staticmethod
    def filename() -> object:
        return _state.running().filename()

    @staticmethod
    def lineno() -> Int:
        return _state.running().lineno()

    @staticmethod
    def filelineno() -> Int:
        return _state.running().filelineno()

    @staticmethod
    def fileno() -> object:
        return _state.running().fileno()

    @staticmethod
    def isfirstline() -> Boolean:
        return _state.running().isfirstline()

    @staticmethod
    def isstdin() -> Boolean:
        return _state.running().isstdin()

    @staticmethod
    def hook_compressed(
        filename: object,
        mode: object,
        *,
        encoding: object = None,
        errors: object = None,
    ) -> File:
        """An `openhook` that reads a `.gz` or a `.bz2` as what it holds."""
        return _opened(
            fileinput.hook_compressed,
            filename,
            mode,
            encoding=an_optional_str(encoding, "hook_compressed", "encoding"),
            errors=an_optional_str(errors, "hook_compressed", "errors"),
        )

    @staticmethod
    def hook_encoded(encoding: object, errors: object = None) -> object:
        """An `openhook` that reads each file in `encoding`."""
        # Python's name, though it is spelled `encoding=` since 3.10.
        native: Any = cast("Any", fileinput).hook_encoded(
            an_optional_str(encoding, "hook_encoded", "encoding"),
            an_optional_str(errors, "hook_encoded", "errors"),
        )
        return _as_block(lambda filename, mode: _opened(native, filename, mode))
