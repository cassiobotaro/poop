"""What the mirrors of `smtplib`, `ftplib`, `imaplib`, `poplib`, `socketserver` and `xmlrpc` share.

Each module raises exceptions of its own beside `OSError`. `answer` raises
the module's as their mirrors, copied with their fields, and every other
failure as `Urllib.request` raises it (ADR 172), so a connection refused is
`ConnectionRefusedError` whichever client met it.
"""

import http.client
import threading
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any, Never, cast
from weakref import WeakKeyDictionary

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.urllib_request import _kind, _mirrored

if TYPE_CHECKING:
    import socketserver
    from collections.abc import Callable, Generator, Mapping

    from poop.types.exceptions import Mirror


def field(name: str) -> Any:  # noqa: ANN401 — a property, for `module_mirror`'s namespace
    """A field the module's exception sets in `__init__`, answered as a POOP value."""

    def read(self: BaseException) -> object:
        return to_poop(vars(self).get(name))

    read.__name__ = name
    return property(read)


def copied(mirror: type[Mirror], exc: BaseException) -> BaseException:
    """`exc` as an instance of `mirror`, with its arguments and fields.

    Copied, not rebuilt: some classes word their arguments in `__init__`, and a
    second pass would word them twice.
    """
    copy = cast("Any", mirror).__new__(mirror, *exc.args)
    copy.args = exc.args
    vars(copy).update(vars(exc))
    return copy


def mirror_of(errors: Mapping[type, Any], exc: BaseException) -> type[Mirror] | None:
    for klass in type(exc).__mro__:
        if klass in errors:
            return errors[klass]
    return None


def answer[R](
    errors: Mapping[type, Any],
    fn: Callable[..., R],
    *args: object,
    **kwargs: object,
) -> R:
    """`fn`'s answer, with the module's failures raised as their mirrors.

    The module's own classes are looked up first: `smtplib`'s descend from
    `OSError`, which would otherwise be raised as the builtin's mirror.
    """
    caught = cast(
        "tuple[type[BaseException], ...]",
        (OSError, http.client.HTTPException, TypeError, ValueError, *errors),
    )
    try:
        return fn(*args, **kwargs)
    except caught as exc:
        mirror = mirror_of(errors, exc)
        if mirror is None:
            raise _mirrored(exc) from None
        raise copied(mirror, exc) from None


def a_str(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def an_optional_str(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else a_str(value, selector, role)


def a_str_or_bytes(value: object, selector: str, role: str) -> str | bytes:
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str or a bytes, got {_kind(value)}"
    )


def a_flag(value: object, selector: str, role: str) -> bool:
    raw = to_python(value)
    if isinstance(raw, bool):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a bool, got {_kind(value)}")


def an_address(value: object, selector: str, role: str) -> tuple[str, int]:
    native = to_python(value)
    if (
        isinstance(native, tuple)
        and len(native) == 2
        and isinstance(native[0], str)
        and isinstance(native[1], int)
        and not isinstance(native[1], bool)
    ):
        return native
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a (str, int) tuple, got {_kind(value)}"
    )


def a_source(value: object, selector: str) -> tuple[str, int] | None:
    if _is_absent(value):
        return None
    return an_address(value, selector, "source_address")


def refuse_instances(name: str, example: str) -> Never:
    raise mirrors.TypeError(
        f"{name} has no instances — send its functions to the class, as in {example}"
    )


# The thread running each native server's `serve_forever`, while it runs.
# Weak, so a server a program drops is not kept alive by having once served.
_SERVING: WeakKeyDictionary[socketserver.BaseServer, int] = WeakKeyDictionary()
_SERVING_LOCK = threading.Lock()


@contextmanager
def serving(native: socketserver.BaseServer) -> Generator[None]:
    """`native` marked as served by this thread, for as long as the block runs.

    Wraps the native `serve_forever`, so `shut_down` can tell whether there is
    a loop to stop, and whether it is the caller's own.
    """
    with _SERVING_LOCK:
        _SERVING[native] = threading.get_ident()
    try:
        yield
    finally:
        with _SERVING_LOCK:
            _SERVING.pop(native, None)


def is_serving(native: socketserver.BaseServer) -> bool:
    with _SERVING_LOCK:
        return native in _SERVING


def shut_down(native: socketserver.BaseServer) -> None:
    """Python's `shutdown`, refused where it would wait forever.

    `socketserver.BaseServer.shutdown` asks the `serve_forever` loop to stop
    and waits until it has. With no loop running it waits forever, and so it
    does when sent from a handler, inside the loop it waits on. POOP has no
    threads (ADR 140), so a program can reach only those two cases, and a
    hang reports nothing; each is refused instead, as `Queue`'s `join` is
    (ADR 284).
    """
    with _SERVING_LOCK:
        thread = _SERVING.get(native)
    if thread is None:
        raise mirrors.RuntimeError(
            "#shutdown would wait forever: serve_forever is not running, so "
            "there is nothing to stop — send server_close to release the server"
        )
    if thread == threading.get_ident():
        raise mirrors.RuntimeError(
            "#shutdown would wait forever: it was sent from inside the "
            "serve_forever it waits on, which cannot stop while it waits"
        )
    native.shutdown()
