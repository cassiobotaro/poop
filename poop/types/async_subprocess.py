"""`asyncio`'s subprocesses: another program, run and read with awaits (ADR 272).

`Async.create_subprocess_exec` and `Async.create_subprocess_shell` answer a
coroutine of a `Process`, whose pipes are the `StreamReader` and
`StreamWriter` of ADR 271. The keywords `Popen` takes are converted as
`Subprocess`'s are.
"""

import asyncio
import subprocess
import sys
from typing import TYPE_CHECKING, Any, Never, Self, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._message import describe_operand
from poop.types._raw import BUFFERS, _faithful
from poop.types._unwrap import _is_absent
from poop.types.async_streams import StreamReader, StreamWriter, mirroring_os_errors
from poop.types.bytes import Bytes
from poop.types.coroutine import Coroutine
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.subprocess_ import _CONVERTERS, _a_stream, _word
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from poop.types.none import NoneClass

# `asyncio`'s pipes carry bytes: it refuses these unless they keep the value
# here, with `ValueError`.
_BYTES_ONLY = {
    "text": False,
    "universal_newlines": False,
    "encoding": None,
    "errors": None,
    "bufsize": 0,
}


def _popen_keywords(selector: str, kwargs: dict[str, object]) -> dict[str, Any]:
    natives: dict[str, Any] = {}
    for name, value in kwargs.items():
        convert = _CONVERTERS.get(name)
        if convert is None or name in {"stdin", "stdout", "stderr", "shell"}:
            raise mirrors.TypeError(
                f"#{selector} got an unexpected keyword argument '{name}'"
            )
        native = convert(value, selector, name)
        if name in _BYTES_ONLY and native not in {_BYTES_ONLY[name], None}:
            raise mirrors.ValueError(
                f"#{selector}'s {name} must be {_BYTES_ONLY[name]}, since its pipes "
                "carry bytes"
            )
        natives[name] = native
    return natives


def _start(selector: str, options: dict[str, object]) -> dict[str, Any]:
    """`asyncio`'s keywords: the three pipes and `limit`, then `Popen`'s."""
    natives: dict[str, Any] = {
        role: _a_stream(options.pop(role), selector, role)
        for role in ("stdin", "stdout", "stderr")
    }
    natives["limit"] = an_int(options.pop("limit"), selector, "limit", 2**16)
    return natives | _popen_keywords(selector, options)


async def _started(
    native: Any,  # noqa: ANN401 — the coroutine `asyncio` answers
) -> Process:
    # A child shares POOP's terminal, so what the program printed comes first.
    sys.stdout.flush()
    sys.stderr.flush()
    return Process._of(await mirroring_os_errors(native))


def create_subprocess_exec(
    command: tuple[object, ...], options: dict[str, object]
) -> Coroutine:
    """`command` is the program and its arguments; `options` the keywords."""
    selector = "create_subprocess_exec"
    words = []
    for value in command:
        word = _word(value)
        if word is None:
            raise mirrors.TypeError(
                f"#{selector}'s program and arguments must be strs, bytes or paths, "
                f"got {describe_operand(value)} among them"
            )
        words.append(word)
    native = asyncio.create_subprocess_exec(*words, **_start(selector, options))
    return Coroutine._of(_started(native))


def create_subprocess_shell(cmd: object, options: dict[str, object]) -> Coroutine:
    selector = "create_subprocess_shell"
    line = _faithful(cmd)
    if not isinstance(line, str | bytes):
        raise mirrors.TypeError(
            f"#{selector}'s cmd must be a str or a bytes, got {describe_operand(cmd)}"
        )
    native = asyncio.create_subprocess_shell(line, **_start(selector, options))
    return Coroutine._of(_started(native))


def _pipe_out(native: asyncio.StreamReader | None) -> StreamReader | NoneClass:
    return none if native is None else StreamReader._of(native)


def _bytes_or_none(raw: bytes | None) -> Bytes | NoneClass:
    return none if raw is None else Bytes(raw)


@final
class Process(Object, name="Process"):
    """A running program, as `asyncio.subprocess.Process` is."""

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: asyncio.subprocess.Process

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "cannot create 'Process' instances — send #create_subprocess_exec "
            "or #create_subprocess_shell to Async"
        )

    @classmethod
    def _of(cls, native: asyncio.subprocess.Process) -> Self:
        process = object.__new__(cls)
        process._native = native
        return process

    @property
    def pid(self) -> Int:
        return Int(self._native.pid)

    @property
    def returncode(self) -> Int | NoneClass:
        code = self._native.returncode
        return none if code is None else Int(code)

    @property
    def stdin(self) -> StreamWriter | NoneClass:
        native = self._native.stdin
        return none if native is None else StreamWriter._of(native)

    @property
    def stdout(self) -> StreamReader | NoneClass:
        return _pipe_out(self._native.stdout)

    @property
    def stderr(self) -> StreamReader | NoneClass:
        return _pipe_out(self._native.stderr)

    def wait(self) -> Coroutine:
        return Coroutine._of(self._waited())

    async def _waited(self) -> Int:
        return Int(await self._native.wait())

    def communicate(self, input: object = none) -> Coroutine:  # noqa: A002 — Python's own name
        data: bytes | None = None
        if not _is_absent(input):
            raw = _faithful(input)
            if not isinstance(raw, BUFFERS):
                raise mirrors.TypeError(
                    "#communicate's input must be a bytes-like object, "
                    f"got {describe_operand(input)}"
                )
            data = bytes(raw)
        return Coroutine._of(self._communicated(data))

    async def _communicated(self, data: bytes | None) -> Tuple:
        out, err = await mirroring_os_errors(self._native.communicate(data))
        return Tuple(_bytes_or_none(out), _bytes_or_none(err))

    def send_signal(self, signal: object) -> NoneClass:
        self._native.send_signal(an_int(signal, "send_signal", "signal"))
        return none

    def terminate(self) -> NoneClass:
        self._native.terminate()
        return none

    def kill(self) -> NoneClass:
        self._native.kill()
        return none

    def __str__(self) -> str:
        return f"<Process {self._native.pid}>"


@final
class AsyncSubprocess(Object, name="subprocess"):
    """`asyncio.subprocess`: its constants and `Process`, as `Async.subprocess.PIPE`."""

    __slots__ = ()

    PIPE = Int(subprocess.PIPE)
    STDOUT = Int(subprocess.STDOUT)
    DEVNULL = Int(subprocess.DEVNULL)
    Process = Process

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Async.subprocess is not called — read its attributes, as in "
            "Async.subprocess.PIPE"
        )
