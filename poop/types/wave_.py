"""`Wave`, the injected class that mirrors Python's `wave` module.

Built as `Bz2` is
(`doc/adr/0181-wave-is-an-injected-class-mirroring-the-wave-module.md`):
`open` is a message of the class, and `Wave_read`, `Wave_write`, `Error` and
the three format constants are its attributes. A WAV file is read and written
through `Wave_read` and `Wave_write`, POOP types answering Python's messages,
over a name, a `Path` or a `File` opened as bytes. The disk is reached with no
sandbox (ADR 111).
"""

import contextlib
import os
import wave
from typing import TYPE_CHECKING, Any, Never, Self, final

from poop.types import mirrors
from poop.types._argument import (
    a_collection,
    a_real_or_exact,
    a_text,
    an_int,
    bytes_like,
)
from poop.types._filelike import filelike
from poop.types._hooked import begun, crossing, past
from poop.types._message import article
from poop.types._mixin import _Mixin
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.bytes import Bytes
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.named_tuple import namedtuple
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass

    type Text = Str | NoneClass | None


# `wave.Error` derives from `Exception` alone.
Error = module_mirror(wave.Error, "Exception")

# What `getparams` answers: a named tuple, as `wave._wave_params` is in Python.
_Params = namedtuple(
    Str("wave_params"),
    Str("nchannels sampwidth framerate nframes comptype compname"),
)


def answer(fn: Callable[..., Any], *args: object) -> Any:  # noqa: ANN401 — wave answers many kinds
    """`fn`'s answer, with a failure raised as its mirror.

    `wave`'s sentences name the file or its parameters, never a call (`file
    does not start with RIFF id`, `# channels not specified`), so they pass
    through unchanged (ADR 38). A file that ends too soon is the `EOFError` it
    is in Python, and a failure on the disk is worded as `Path`'s are.
    """
    try:
        return on_disk(fn, *args)
    except wave.Error as exc:
        reraise_programs_own(exc)
        raise Error(str(exc)) from None
    except EOFError as exc:
        reraise_programs_own(exc)
        raise mirrors.EOFError(str(exc)) from None


def target(value: object, selector: str) -> object:
    """What `wave` takes as its file: a name, a path, or a file opened as bytes."""
    value = pathed(value)
    if isinstance(value, File) and value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    if isinstance(value, PurePath):
        return os.fspath(value._native)
    raw = getattr(value, "_value", value)
    if isinstance(raw, str | bytes) and not isinstance(value, File):
        return raw
    raise mirrors.TypeError(
        f"#{selector} expects a str, a path or a file opened as bytes, "
        f"got {article(type(value).__name__)}"
    )


class _Writer(wave.Wave_write):
    """Python's writer, quiet when collected unclosed.

    Python's closes itself when collected, and a failure then, such as a
    writer never told its channels, is printed as an `Exception ignored`
    traceback through `wave`'s own lines. A program that drops a writer has
    already been told by `close`, or has not asked; either way the traceback
    is not POOP's to show.
    """

    def __del__(self) -> None:
        with contextlib.suppress(wave.Error, OSError, ValueError):
            self.close()


def _open(f: Any, mode: str | None) -> wave.Wave_read | wave.Wave_write:  # noqa: ANN401 — a name or any file wave takes
    """`wave.open`, with the writer `_Writer` is."""
    if mode is None:
        mode = getattr(f, "mode", "rb")
    if mode in {"w", "wb"}:
        return _Writer(f)
    return wave.open(f, mode)


def _params(native: wave.Wave_read | wave.Wave_write) -> object:
    p = answer(native.getparams)
    return _Params(
        Int(p.nchannels),
        Int(p.sampwidth),
        Int(p.framerate),
        Int(p.nframes),
        Str(p.comptype),
        Str(p.compname),
    )


# What a wave file asks itself for: `getparams` each parameter, `setparams` the
# message that sets each, `writeframes` to write them, and `With` to close.
_HOOKS = {
    name: crossing(name)
    for kind in (wave.Wave_read, wave.Wave_write)
    for name in vars(kind)
    if name.startswith(("get", "set")) or name in {"close", "writeframesraw"}
}


class _WaveMixin(_Mixin):
    """What `Wave_read` and `Wave_write` both answer."""

    __slots__ = ()  # empty, as `_Mixin` says every mixin's must be

    _native: Any

    def getnchannels(self) -> Int:
        return Int(answer(past(self._native).getnchannels))

    def getsampwidth(self) -> Int:
        return Int(answer(past(self._native).getsampwidth))

    def getframerate(self) -> Int:
        return Int(answer(past(self._native).getframerate))

    def getnframes(self) -> Int:
        return Int(answer(past(self._native).getnframes))

    def getcomptype(self) -> Str:
        return Str(answer(past(self._native).getcomptype))

    def getcompname(self) -> Str:
        return Str(answer(past(self._native).getcompname))

    def getformat(self) -> Int:
        return Int(answer(past(self._native).getformat))

    def getparams(self) -> object:
        return _params(past(self._native))

    def tell(self) -> Int:
        return Int(answer(past(self._native).tell))

    def close(self) -> NoneClass:
        answer(past(self._native).close)
        return none

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        answer(self._native.close)


@final
class Wave_read(_WaveMixin, Object, name="Wave_read"):  # noqa: N801 — wave's own name
    """A WAV file being read: `Wave.open("tone.wav")`.

    Built from a name, a path or a file opened as bytes, as Python's is. A
    context manager for `With`, which closes it.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, f: object) -> None:
        file = target(f, "Wave_read")
        answer(begun(self, wave.Wave_read, _HOOKS), file)

    @classmethod
    def _of(cls, native: wave.Wave_read) -> Wave_read:
        reader = object.__new__(cls)
        reader._native = native
        return reader

    def readframes(self, nframes: Int | int) -> Bytes:
        return Bytes(
            answer(
                past(self._native).readframes, an_int(nframes, "readframes", "nframes")
            )
        )

    def rewind(self) -> NoneClass:
        answer(past(self._native).rewind)
        return none

    def setpos(self, pos: Int | int) -> NoneClass:
        answer(past(self._native).setpos, an_int(pos, "setpos", "pos"))
        return none

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class Wave_write(_WaveMixin, Object, name="Wave_write"):  # noqa: N801 — wave's own name
    """A WAV file being written: `Wave.open("tone.wav", "wb")`.

    Built from a name, a path or a file opened as bytes, as Python's is. Its
    parameters are set before the first frame is written. A context manager
    for `With`, which closes it and so writes the header.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    def __init__(self, f: object) -> None:
        file = target(f, "Wave_write")
        answer(begun(self, _Writer, _HOOKS), file)

    @classmethod
    def _of(cls, native: wave.Wave_write) -> Wave_write:
        writer = object.__new__(cls)
        writer._native = native
        return writer

    def setnchannels(self, nchannels: Int | int) -> NoneClass:
        answer(
            past(self._native).setnchannels,
            an_int(nchannels, "setnchannels", "nchannels"),
        )
        return none

    def setsampwidth(self, sampwidth: Int | int) -> NoneClass:
        answer(
            past(self._native).setsampwidth,
            an_int(sampwidth, "setsampwidth", "sampwidth"),
        )
        return none

    def setframerate(self, framerate: object) -> NoneClass:
        answer(
            past(self._native).setframerate,
            a_real_or_exact(framerate, "setframerate"),
        )
        return none

    def setnframes(self, nframes: Int | int) -> NoneClass:
        answer(past(self._native).setnframes, an_int(nframes, "setnframes", "nframes"))
        return none

    def setcomptype(self, comptype: Str | str, compname: Str | str) -> NoneClass:
        answer(
            past(self._native).setcomptype,
            a_text(comptype, "setcomptype", "comptype", "NONE"),
            a_text(compname, "setcomptype", "compname", "not compressed"),
        )
        return none

    def setformat(self, format: Int | int) -> NoneClass:  # noqa: A002 — wave's own name
        answer(past(self._native).setformat, an_int(format, "setformat", "format"))
        return none

    def setparams(self, params: object) -> NoneClass:
        values = list(a_collection(params, "setparams"))
        if len(values) not in {6, 7}:
            raise mirrors.TypeError(
                f"#setparams expects six or seven values, got {len(values)}"
            )
        native = [
            an_int(values[0], "setparams", "nchannels"),
            an_int(values[1], "setparams", "sampwidth"),
            a_real_or_exact(values[2], "setparams"),
            an_int(values[3], "setparams", "nframes"),
            a_text(values[4], "setparams", "comptype", "NONE"),
            a_text(values[5], "setparams", "compname", "not compressed"),
        ]
        if len(values) == 7:  # the seventh is the format
            native.append(an_int(values[6], "setparams", "format"))
        answer(past(self._native).setparams, tuple(native))
        return none

    def writeframesraw(self, data: object) -> NoneClass:
        answer(past(self._native).writeframesraw, bytes_like(data, "writeframesraw"))
        return none

    def writeframes(self, data: object) -> NoneClass:
        answer(past(self._native).writeframes, bytes_like(data, "writeframes"))
        return none

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class Wave(Object, name="Wave"):
    """Python's `wave`, as a class: `Wave.open("tone.wav")`.

    Every name in Python 3.15's `wave.__all__`. `tests/test_types/test_wave.py`
    holds the class to it, so a name a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    Error = Error
    Wave_read = Wave_read
    Wave_write = Wave_write
    WAVE_FORMAT_PCM = Int(wave.WAVE_FORMAT_PCM)
    WAVE_FORMAT_IEEE_FLOAT = Int(wave.WAVE_FORMAT_IEEE_FLOAT)
    WAVE_FORMAT_EXTENSIBLE = Int(wave.WAVE_FORMAT_EXTENSIBLE)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Wave has no instances — send its functions to the class, "
            'as in Wave.open("tone.wav")'
        )

    @staticmethod
    def open(f: object, mode: Text = None) -> Wave_read | Wave_write:
        native_file = target(f, "open")
        raw_mode = None if _is_absent(mode) else a_text(mode, "open", "mode", "rb")
        native = answer(_open, native_file, raw_mode)
        if isinstance(native, wave.Wave_write):
            return Wave_write._of(native)
        return Wave_read._of(native)
