"""`asyncio`'s streams: a connection read and written with awaits (ADR 271).

`Async.open_connection` answers a `StreamReader` and a `StreamWriter`, and
`Async.start_server` a `Server` that hands each client its own pair to a
block. Each wraps `asyncio`'s, so the event loop moves the bytes; what a
program holds is POOP's, and what it hands is unwrapped on the way in.
"""

import asyncio
from inspect import isawaitable
from typing import TYPE_CHECKING, Any, Never, Self, final

from poop.types import mirrors
from poop.types._argument import a_text, an_int
from poop.types._bridge import to_poop, to_python
from poop.types._error_fields import built
from poop.types._message import describe_operand
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent
from poop.types.async_future import coroutine_of
from poop.types.async_generator import walk
from poop.types.block import _require_block
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.coroutine import Coroutine
from poop.types.exceptions import module_mirror
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import _mirrored
from poop.types.ssl_ import a_context
from poop.types.string import Str
from poop.types.threading_ import a_timeout
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass


IncompleteReadError = module_mirror(
    asyncio.IncompleteReadError,
    "EOFError",
    built(asyncio.IncompleteReadError, "partial", "expected"),
)
LimitOverrunError = module_mirror(
    asyncio.LimitOverrunError,
    "Exception",
    built(asyncio.LimitOverrunError, "consumed"),
)


async def mirroring_os_errors[T](step: Awaitable[T]) -> T:
    """`step`'s answer, with an `OSError` raised as its mirror, as `Path`'s are."""
    try:
        return await step
    except OSError as exc:
        reraise_programs_own(exc)
        raise _mirrored(exc) from None


async def _poop[T](step: Awaitable[T], into: Callable[[T], object]) -> object:
    return into(await mirroring_os_errors(step))


def _data(value: object, selector: str) -> bytes:
    """The bytes behind `value`: a bytes, a bytearray or a memoryview, as
    Python's streams take."""
    raw = _faithful(value)
    if isinstance(raw, bytes | bytearray | memoryview):
        return bytes(raw)
    raise mirrors.TypeError(
        f"#{selector} takes a bytes, a bytearray or a memoryview, "
        f"got {describe_operand(value)}"
    )


def _no_instances(name: str, instead: str) -> Never:
    raise mirrors.TypeError(f"cannot create '{name}' instances — {instead}")


def _host(value: object, selector: str) -> str | None:
    if _is_absent(value):
        return None
    if isinstance(value, Str):
        return str(value)
    raise mirrors.TypeError(
        f"#{selector}'s host must be a str or none, got {describe_operand(value)}"
    )


def _port(value: object, selector: str) -> int | None:
    return None if _is_absent(value) else an_int(value, selector, "port")


def _path(value: object, selector: str) -> str:
    native = to_python(value)
    if isinstance(native, str):
        return native
    path = getattr(value, "_native", None)
    if path is not None and hasattr(path, "__fspath__"):
        return str(path)
    raise mirrors.TypeError(
        f"#{selector}'s path must be a str or a Path, got {describe_operand(value)}"
    )


def _limit(value: object, selector: str) -> int:
    return an_int(value, selector, "limit", _DEFAULT_LIMIT)


# `asyncio.streams`' own default buffer limit, which it does not export.
_DEFAULT_LIMIT = 2**16


def _pair(natives: tuple[asyncio.StreamReader, asyncio.StreamWriter]) -> Tuple:
    reader, writer = natives
    return Tuple(StreamReader._of(reader), StreamWriter._of(writer))


@final
class StreamReader(Object, name="StreamReader"):
    """The reading end of a connection; each read answers a coroutine."""

    __slots__ = ("_native",)

    _native: asyncio.StreamReader

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        _no_instances("StreamReader", "send #open_connection to Async")

    @classmethod
    def _of(cls, native: asyncio.StreamReader) -> Self:
        reader = object.__new__(cls)
        reader._native = native
        return reader

    def read(self, n: object = -1) -> Coroutine:
        size = an_int(n, "read", "n")
        return Coroutine._of(_poop(self._native.read(size), Bytes))

    def readline(self) -> Coroutine:
        return Coroutine._of(_poop(self._native.readline(), Bytes))

    def readexactly(self, n: object) -> Coroutine:
        size = an_int(n, "readexactly", "n")
        return Coroutine._of(_poop(self._native.readexactly(size), Bytes))

    def readuntil(self, separator: object = MISSING) -> Coroutine:
        mark = b"\n" if separator is MISSING else _data(separator, "readuntil")
        return Coroutine._of(_poop(self._native.readuntil(mark), Bytes))

    def at_eof(self) -> Boolean:
        return to_boolean(self._native.at_eof())

    def do(self, block: Callable[[object], object] | MISSING = MISSING) -> Coroutine:
        """`async for line in reader: block(line)`, as a coroutine answering `none`."""
        if block is MISSING:
            raise mirrors.TypeError(
                "#do takes a block, got nothing — write .do(lambda line: …)"
            )
        _require_block(block, "#do's argument", "write .do(lambda line: …)")
        return Coroutine._of(walk(self, block))

    def __aiter__(self) -> Self:
        return self

    async def __anext__(self) -> Bytes:
        """The next line, as `async for line in reader` reads it."""
        line = await mirroring_os_errors(self._native.readline())
        if not line:
            raise mirrors.StopAsyncIteration
        return Bytes(line)

    def __str__(self) -> str:
        return "<StreamReader>"


@final
class StreamWriter(Object, name="StreamWriter"):
    """The writing end of a connection: writes are buffered, `drain` waits."""

    __slots__ = ("_native",)

    _native: asyncio.StreamWriter

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        _no_instances("StreamWriter", "send #open_connection to Async")

    @classmethod
    def _of(cls, native: asyncio.StreamWriter) -> Self:
        writer = object.__new__(cls)
        writer._native = native
        return writer

    def write(self, data: object) -> NoneClass:
        self._native.write(_data(data, "write"))
        return none

    def writelines(self, lines: object) -> NoneClass:
        handed = to_python(lines)
        if not isinstance(handed, list | tuple):
            raise mirrors.TypeError(
                f"#writelines takes a list of bytes, got {describe_operand(lines)}"
            )
        self._native.writelines([_data(line, "writelines") for line in handed])
        return none

    def start_tls(
        self,
        sslcontext: object,
        *,
        server_hostname: object = None,
        ssl_handshake_timeout: object = None,
        ssl_shutdown_timeout: object = None,
    ) -> Coroutine:
        """Turns the connection into a TLS one, as after `STARTTLS`."""
        name = "start_tls"
        context = a_context(sslcontext, name, "sslcontext")
        if context is None:
            raise mirrors.TypeError("#start_tls needs an SSLContext, got None")
        upgraded = self._native.start_tls(
            context,
            server_hostname=None
            if _is_absent(server_hostname)
            else a_text(server_hostname, name, "server_hostname", ""),
            ssl_handshake_timeout=a_timeout(ssl_handshake_timeout, name, None),
            ssl_shutdown_timeout=a_timeout(ssl_shutdown_timeout, name, None),
        )
        return Coroutine._of(_poop(upgraded, lambda _: none))

    def drain(self) -> Coroutine:
        return Coroutine._of(_poop(self._native.drain(), lambda _: none))

    def write_eof(self) -> NoneClass:
        self._native.write_eof()
        return none

    def can_write_eof(self) -> Boolean:
        return to_boolean(self._native.can_write_eof())

    def close(self) -> NoneClass:
        self._native.close()
        return none

    def is_closing(self) -> Boolean:
        return to_boolean(self._native.is_closing())

    def wait_closed(self) -> Coroutine:
        return Coroutine._of(_poop(self._native.wait_closed(), lambda _: none))

    def get_extra_info(self, name: object, default: object = none) -> object:
        if not isinstance(name, Str):
            raise mirrors.TypeError(
                f"#get_extra_info's name must be a str, got {describe_operand(name)}"
            )
        # The transport's own objects (`socket`, `sslcontext`) are the event
        # loop's; the addresses and the peer's certificate are plain values.
        if str(name) in {"socket", "sslcontext", "ssl_object", "pipe", "subprocess"}:
            raise mirrors.ValueError(
                f"#get_extra_info answers addresses and the peer's certificate, "
                f"not the transport's {name}"
            )
        answer = self._native.get_extra_info(str(name), MISSING)
        return default if answer is MISSING else to_poop(answer)

    def __str__(self) -> str:
        return "<StreamWriter>"


def _handler(block: object, selector: str) -> Callable[..., Any]:
    """`block`, as the callback `asyncio` hands each client's reader and writer."""
    if not callable(block):
        raise mirrors.TypeError(
            f"#{selector}'s client_connected_cb must be a block over a reader and "
            f"a writer, got {describe_operand(block)}"
        )

    def connected(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> object:
        answer = block(StreamReader._of(reader), StreamWriter._of(writer))
        # A coroutine is scheduled as a task by `asyncio`, as an async
        # callback's is; anything else was the whole of the work.
        return coroutine_of(answer) if isawaitable(answer) else None

    return connected


@final
class Server(Object, name="Server"):
    """What `Async.start_server` answers: a listening socket, entered with `AsyncWith`."""

    __slots__ = ("_native",)

    _native: asyncio.Server

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        _no_instances("Server", "send #start_server to Async")

    @classmethod
    def _of(cls, native: asyncio.Server) -> Self:
        server = object.__new__(cls)
        server._native = native
        return server

    @property
    def sockets(self) -> Tuple:
        """The addresses the server listens on, one per socket.

        Python answers the sockets, which a program reads for `getsockname()`;
        the event loop owns them, so POOP answers what that read would.
        """
        return Tuple(*(to_poop(s.getsockname()) for s in self._native.sockets))

    def is_serving(self) -> Boolean:
        return to_boolean(self._native.is_serving())

    def close(self) -> NoneClass:
        self._native.close()
        return none

    def close_clients(self) -> NoneClass:
        self._native.close_clients()
        return none

    def abort_clients(self) -> NoneClass:
        self._native.abort_clients()
        return none

    def start_serving(self) -> Coroutine:
        return Coroutine._of(_poop(self._native.start_serving(), lambda _: none))

    def serve_forever(self) -> Coroutine:
        return Coroutine._of(_poop(self._native.serve_forever(), lambda _: none))

    def wait_closed(self) -> Coroutine:
        return Coroutine._of(_poop(self._native.wait_closed(), lambda _: none))

    async def __aenter__(self) -> Self:
        await self._native.__aenter__()
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self._native.__aexit__(None, None, None)

    def __str__(self) -> str:
        return "<Server>"


def open_connection(
    host: object, port: object, *, limit: object, ssl: object
) -> Coroutine:
    native = asyncio.open_connection(
        _host(host, "open_connection"),
        _port(port, "open_connection"),
        limit=_limit(limit, "open_connection"),
        ssl=a_context(ssl, "open_connection", "ssl"),
    )
    return Coroutine._of(_poop(native, _pair))


def open_unix_connection(path: object, *, limit: object) -> Coroutine:
    native = asyncio.open_unix_connection(
        _path(path, "open_unix_connection"),
        limit=_limit(limit, "open_unix_connection"),
    )
    return Coroutine._of(_poop(native, _pair))


def start_server(
    block: object, host: object, port: object, *, limit: object, ssl: object
) -> Coroutine:
    native = asyncio.start_server(
        _handler(block, "start_server"),
        _host(host, "start_server"),
        _port(port, "start_server"),
        limit=_limit(limit, "start_server"),
        ssl=a_context(ssl, "start_server", "ssl"),
    )
    return Coroutine._of(_poop(native, Server._of))


def start_unix_server(block: object, path: object, *, limit: object) -> Coroutine:
    native = asyncio.start_unix_server(
        _handler(block, "start_unix_server"),
        _path(path, "start_unix_server"),
        limit=_limit(limit, "start_unix_server"),
    )
    return Coroutine._of(_poop(native, Server._of))
