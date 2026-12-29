"""`Mailbox`, the injected class that mirrors Python's `mailbox` module.

Built as `Dbm` is
(`doc/adr/0183-mailbox-is-an-injected-class-mirroring-the-mailbox-module.md`):
four of the five formats, `mbox`, `Maildir`, `MH` and `MMDF`, are POOP types
built from a path and read and written with `Dict`'s spelling, `at`, `at_put`,
`includes`, `keys` and `len`. What a mailbox answers is a message, a subclass
of `Email`'s `Message` (ADR 145) that adds its format's flags or sequences. The disk is reached with no sandbox (ADR 111).
"""

import email.message
import mailbox
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, ClassVar, Never, Self, cast, final

from poop.types import mirrors
from poop.types._at import no_key, nothing_to_remove
from poop.types._bridge import to_poop, to_python
from poop.types._conversion import seconds_of
from poop.types._hooked import begun, crossing, past, stands_for
from poop.types._iterable_mixin import _IterableMixin
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._unwrap import _is_absent, _unwrap_bool, as_flag
from poop.types.boolean import Boolean, to_boolean
from poop.types.bytes import Bytes
from poop.types.email_ import _HOOKS as _HOOKS_OF_EMAIL
from poop.types.email_ import Message
from poop.types.exceptions import PoopExcMeta, module_mirror
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.mapping_proxy import entries_of
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import _mirrored, a_segment
from poop.types.string import Str
from poop.types.tuple import Tuple
lazy from poop.types.dict import Dict

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator, Mapping

    from poop.types.none import NoneClass

    type Flag = Boolean | NoneClass | None

Error = module_mirror(mailbox.Error, "Exception")
NoSuchMailboxError = module_mirror(mailbox.NoSuchMailboxError, Error)
NotEmptyError = module_mirror(mailbox.NotEmptyError, Error)
ExternalClashError = module_mirror(mailbox.ExternalClashError, Error)
FormatError = module_mirror(mailbox.FormatError, Error)

_ERRORS: tuple[tuple[type[Exception], Any], ...] = (
    (mailbox.NoSuchMailboxError, NoSuchMailboxError),
    (mailbox.NotEmptyError, NotEmptyError),
    (mailbox.ExternalClashError, ExternalClashError),
    (mailbox.FormatError, FormatError),
    (mailbox.Error, Error),
)


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with a failure raised as its mirror.

    `mailbox`'s sentences name a path or a folder, never a call (`Folder
    contains message(s): work`), so they pass through unchanged (ADR 38).
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        for native, mirror in _ERRORS:
            if isinstance(exc, native):
                raise mirror(str(exc)) from None
        if isinstance(exc, OSError):
            raise _mirrored(exc) from None
        if isinstance(exc, ValueError):
            raise mirrored_value_error(exc) from None
        raise


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _a_str(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _a_number(value: object, selector: str, role: str) -> float:
    raw = seconds_of(value)
    if raw is not MISSING:
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a number, got {_kind(value)}"
    )


def _a_message(value: object, selector: str) -> Any:  # noqa: ANN401 — what `mailbox` takes
    """The native message, `str` or `bytes` a mailbox stores."""
    if isinstance(value, Message):
        return value._native
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    if isinstance(raw, bytearray):
        return bytes(raw)
    raise mirrors.TypeError(
        f"#{selector}'s message must be a message, a str or a bytes, got {_kind(value)}"
    )


def _strs(value: object, selector: str, role: str) -> list[str]:
    if not isinstance(value, Iterable) or isinstance(value, Str):
        raise mirrors.TypeError(
            f"#{selector}'s {role} must be a collection of str, got {_kind(value)}"
        )
    return [_a_str(v, selector, role) for v in value]


# --- messages ------------------------------------------------------------------


# What a format's message is asked beyond what every message is.
_MESSAGE_HOOKS = _HOOKS_OF_EMAIL | {
    name: crossing(name)
    for kind in (mailbox.MaildirMessage, mailbox.mboxMessage, mailbox.MHMessage)
    for name in dir(kind)
    if not name.startswith("_") and not hasattr(email.message.Message, name)
}


class MailboxMessage(Message, name="Message"):
    """Python's `mailbox.Message`: `Mailbox.Message(text)`.

    An `Email` message (ADR 145) built from another message, a `str` or a
    `bytes`, or empty; each format's message adds what that format keeps.
    Built from a message of another format, it converts that format's state
    as Python does.
    """

    __slots__ = ()

    _NATIVE: Any = mailbox.Message
    _ASKED: ClassVar[Mapping[str, Callable[..., object]]] = _MESSAGE_HOOKS

    def __init__(self, message: object = None) -> None:
        native = (
            None if _is_absent(message) else _a_message(message, type(self).__name__)
        )
        self._begin(native)


class _FlagsMixin(MailboxMessage, name="Message"):
    """`get_flags` and friends, which `MaildirMessage`, `mboxMessage` and
    `MMDFMessage` share."""

    __slots__ = ()

    def get_flags(self) -> Str:
        return Str(past(self._native).get_flags())

    def set_flags(self, flags: Str) -> NoneClass:
        past(self._native).set_flags(_a_str(flags, "set_flags", "flags"))
        return none

    def add_flag(self, flag: Str) -> NoneClass:
        past(self._native).add_flag(_a_str(flag, "add_flag", "flag"))
        return none

    def remove_flag(self, flag: Str) -> NoneClass:
        past(self._native).remove_flag(_a_str(flag, "remove_flag", "flag"))
        return none


@final
class MaildirMessage(_FlagsMixin, name="MaildirMessage"):
    """Python's `mailbox.MaildirMessage`: its subdirectory, flags, date and info."""

    __slots__ = ()

    _NATIVE: Any = mailbox.MaildirMessage

    def get_subdir(self) -> Str:
        return Str(past(self._native).get_subdir())

    def set_subdir(self, subdir: Str) -> NoneClass:
        _answer(past(self._native).set_subdir, _a_str(subdir, "set_subdir", "subdir"))
        return none

    def get_date(self) -> Float:
        return Float(float(past(self._native).get_date()))

    def set_date(self, date: object) -> NoneClass:
        past(self._native).set_date(_a_number(date, "set_date", "date"))
        return none

    def get_info(self) -> Str:
        return Str(past(self._native).get_info())

    def set_info(self, info: Str) -> NoneClass:
        _answer(past(self._native).set_info, _a_str(info, "set_info", "info"))
        return none


def _a_time(value: object) -> Any:  # noqa: ANN401 — what `set_from` takes
    if _is_absent(value):
        return None
    if isinstance(value, Boolean) and bool(value):
        return True
    if isinstance(value, Tuple):
        return tuple(_faithful(v) for v in value)
    raise mirrors.TypeError(
        f"#set_from's time_ must be a time tuple or True, got {_kind(value)}"
    )


class _MboxMMDFMessage(_FlagsMixin, name="Message"):
    """What `mboxMessage` and `MMDFMessage` share: the `From ` line."""

    __slots__ = ()

    def get_from(self) -> Str:
        return Str(past(self._native).get_from())

    def set_from(self, from_: Str, time_: object = None) -> NoneClass:
        _answer(
            past(self._native).set_from,
            _a_str(from_, "set_from", "from_"),
            _a_time(time_),
        )
        return none


@final
class MboxMessage(_MboxMMDFMessage, name="mboxMessage"):
    """Python's `mailbox.mboxMessage`: its `From ` line and status flags."""

    __slots__ = ()

    _NATIVE: Any = mailbox.mboxMessage


@final
class MMDFMessage(_MboxMMDFMessage, name="MMDFMessage"):
    """Python's `mailbox.MMDFMessage`: as `mboxMessage`, for MMDF."""

    __slots__ = ()

    _NATIVE: Any = mailbox.MMDFMessage


@final
class MHMessage(MailboxMessage, name="MHMessage"):
    """Python's `mailbox.MHMessage`: the sequences it belongs to."""

    __slots__ = ()

    _NATIVE: Any = mailbox.MHMessage

    def get_sequences(self) -> List:
        return List(*(Str(s) for s in past(self._native).get_sequences()))

    def set_sequences(self, sequences: object) -> NoneClass:
        past(self._native).set_sequences(_strs(sequences, "set_sequences", "sequences"))
        return none

    def add_sequence(self, sequence: Str) -> NoneClass:
        past(self._native).add_sequence(_a_str(sequence, "add_sequence", "sequence"))
        return none

    def remove_sequence(self, sequence: Str) -> NoneClass:
        past(self._native).remove_sequence(
            _a_str(sequence, "remove_sequence", "sequence")
        )
        return none


# Most derived first: a native matches the first class it is an instance of.
_MESSAGES: tuple[tuple[type, type[MailboxMessage]], ...] = (
    (mailbox.MaildirMessage, MaildirMessage),
    (mailbox.mboxMessage, MboxMessage),
    (mailbox.MMDFMessage, MMDFMessage),
    (mailbox.MHMessage, MHMessage),
    (mailbox.Message, MailboxMessage),
)


def _message(native: Any) -> Message:  # noqa: ANN401 — any native message
    """A message `mailbox` answered, as the POOP type of its format."""
    if (own := stands_for(native)) is not None:
        return own
    for kind, cls in _MESSAGES:
        if isinstance(native, kind):
            message = object.__new__(cls)
            message._native = native
            return message
    return Message._of(native)


def _seen(native: object) -> object:
    """What a mailbox sends itself, as the program's override reads it."""
    if isinstance(native, email.message.Message):
        return _message(native)
    return Str(native) if isinstance(native, str) else to_poop(native)


def _sent(value: object) -> object:
    """What the program's override answers, as `mailbox` takes it."""
    if isinstance(value, Message):
        return value._native
    if isinstance(value, (List, Tuple)):
        return type(to_python(value))(_sent(item) for item in value)
    return to_python(value)


def _walking(name: str) -> Callable[..., object]:
    def send(poop: object) -> object:
        return map(_sent, getattr(poop, name)())

    return send


# What a mailbox asks itself for: every message Python's formats answer.
_HOOKS = {
    name: _walking(name) if name.startswith("iter") else crossing(name, _seen, _sent)
    for name in {*dir(mailbox.Maildir), *dir(mailbox.MH), *dir(mailbox.mbox)}
    if not name.startswith("_")
}


# --- mailboxes -----------------------------------------------------------------


@final
class MailboxIterator(_IteratorBase[Any], name="mailbox_iterator"):
    """What `iterkeys`, `itervalues` and `iteritems` answer, in the mailbox's order."""

    __slots__ = ()


def _factory(value: object, selector: str) -> Any:  # noqa: ANN401 — a native message class
    """The native class behind one of `Mailbox`'s message types, or `None`."""
    if _is_absent(value):
        return None
    if isinstance(value, type) and issubclass(value, MailboxMessage):
        if value.__module__ == "builtins":
            return value._NATIVE
        # The program's own class, made of the file `mailbox` opens.
        return lambda file: value(Bytes(file.read()))._native
    raise mirrors.TypeError(
        f"#{selector}'s factory must be one of Mailbox's message types, "
        f"as Mailbox.mboxMessage, got {_kind(value)}"
    )


def _create(value: object, selector: str) -> bool:
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(f"#{selector}'s create must be a bool, got {_kind(value)}")


# What a native iterator that is done answers.
_END = object()


class BaseMailbox(_IterableMixin[Object], Object, name="Mailbox"):
    """Python's `mailbox.Mailbox`, the base of the formats.

    Read and written with `Dict`'s spelling: `box.at(key)` is `box[key]`,
    `box.at_put(key, message)` is `box[key] = message`, and the collection
    messages walk the messages, as iterating a mailbox does in Python.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: Any

    _NATIVE: Any = None
    # The kind of a key: `int` for every format but `Maildir`'s `str`.
    _KEY: type = int

    def __init__(
        self, path: object = None, factory: object = None, create: object = True
    ) -> None:
        name = type(self).__name__
        if self._NATIVE is None:
            raise mirrors.TypeError(
                "Mailbox.Mailbox has no constructor — open one of its formats, "
                'as in Mailbox.mbox("inbox")'
            )
        _answer(
            begun(self, self._NATIVE, _HOOKS),
            a_segment(path, name),
            _factory(factory, name),
            _create(create, name),
        )

    @classmethod
    def _of(cls, native: Any) -> BaseMailbox:  # noqa: ANN401 — a native mailbox
        box = object.__new__(cls)
        box._native = native
        return box

    def _key(self, value: object, selector: str) -> object:
        raw = _faithful(value)
        if isinstance(raw, self._KEY) and not isinstance(raw, bool):
            return raw
        wanted = "a str" if self._KEY is str else "an int"
        raise mirrors.TypeError(
            f"#{selector}'s key must be {wanted}, got {_kind(value)}"
        )

    def _poop_key(self, key: object) -> Object:
        return cast("Object", to_poop(key))

    def _each(self, walk: Any, seen: Callable[[Any], object]) -> Iterator[Any]:  # noqa: ANN401 — a native iterator's maker
        """What `mailbox` walks, a step at a time, as Python's generators do."""
        items = _answer(walk)
        while (item := _answer(next, items, _END)) is not _END:
            yield seen(item)

    def __iter__(self) -> Iterator[Object]:
        return self._each(self._native.itervalues, _message)

    # --- adding and removing ---

    def add(self, message: object) -> Object:
        return self._poop_key(
            _answer(past(self._native).add, _a_message(message, "add"))
        )

    def remove(self, key: object) -> NoneClass:
        native = self._key(key, "remove")
        try:
            _answer(past(self._native).remove, native)
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, native) from None
        return none

    def discard(self, key: object) -> NoneClass:
        _answer(past(self._native).discard, self._key(key, "discard"))
        return none

    def at_put(self, key: object, message: object) -> object:
        native = self._key(key, "at_put")
        try:
            _answer(self._native.__setitem__, native, _a_message(message, "at_put"))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, native) from None
        return message

    # --- reading ---

    def _read(self, fn: Callable[..., Any], key: object, selector: str) -> Any:  # noqa: ANN401 — the native's answer
        native = self._key(key, selector)
        try:
            return _answer(fn, native)
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, native) from None

    def at(self, key: object) -> Message:
        return _message(self._read(self._native.__getitem__, key, "at"))

    def get_message(self, key: object) -> Message:
        return _message(self._read(past(self._native).get_message, key, "get_message"))

    def get_string(self, key: object) -> Str:
        return Str(self._read(past(self._native).get_string, key, "get_string"))

    def get_bytes(self, key: object) -> Bytes:
        return Bytes(self._read(past(self._native).get_bytes, key, "get_bytes"))

    def get(self, key: object, default: object = None) -> object:
        native = self._key(key, "get")
        found = _answer(past(self._native).get, native)
        if found is None:
            return none if _is_absent(default) else default
        return _message(found)

    def includes(self, key: object) -> Boolean:
        raw = _faithful(key)
        if not isinstance(raw, self._KEY) or isinstance(raw, bool):
            return to_boolean(False)
        return to_boolean(_answer(self._native.__contains__, raw))

    def len(self) -> Int:
        return Int(_answer(len, self._native))

    def __bool__(self) -> bool:
        return bool(self._native)

    def keys(self) -> List:
        return List(*(self._poop_key(k) for k in _answer(past(self._native).keys)))

    def values(self) -> List:
        return List(*(_message(m) for m in _answer(past(self._native).values)))

    def items(self) -> List:
        return List(
            *(
                Tuple(self._poop_key(k), _message(m))
                for k, m in _answer(past(self._native).items)
            )
        )

    def iterkeys(self) -> MailboxIterator:
        return MailboxIterator(self._each(past(self._native).iterkeys, self._poop_key))

    def itervalues(self) -> MailboxIterator:
        return MailboxIterator(self._each(past(self._native).itervalues, _message))

    def iteritems(self) -> MailboxIterator:
        return MailboxIterator(
            self._each(
                past(self._native).iteritems,
                lambda pair: Tuple(self._poop_key(pair[0]), _message(pair[1])),
            )
        )

    # --- whole-mailbox changes ---

    def pop(self, key: object, default: object = None) -> object:
        native = self._key(key, "pop")
        found = _answer(past(self._native).pop, native)
        if found is None:
            return none if _is_absent(default) else default
        return _message(found)

    def popitem(self) -> Tuple:
        try:
            key, message = _answer(past(self._native).popitem)
        except KeyError as exc:
            reraise_programs_own(exc)
            raise nothing_to_remove(self) from None
        return Tuple(self._poop_key(key), _message(message))

    def clear(self) -> NoneClass:
        _answer(past(self._native).clear)
        return none

    def update(self, arg: object) -> NoneClass:
        if isinstance(arg, BaseMailbox):
            pairs: Any = arg.items()
        elif (entries := entries_of(arg)) is not None:
            pairs = (Tuple(key, value) for key, value in entries.items())
        elif isinstance(arg, Iterable):
            pairs = arg
        else:
            raise mirrors.TypeError(
                f"#update's arg must be a mailbox, a dict or a collection of "
                f"pairs, got {_kind(arg)}"
            )
        missing = False
        for pair in pairs:
            if not isinstance(pair, (Tuple, List)) or len(pair) != 2:
                raise mirrors.TypeError(
                    f"#update's arg must hold (key, message) pairs, got {_kind(pair)}"
                )
            key, message = pair
            # As in Python, a key the box lacks stops none of the others.
            try:
                self.at_put(key, message)
            except KeyError:
                missing = True
        if missing:
            raise mirrors.KeyError("No message with key(s)")
        return none

    def flush(self) -> NoneClass:
        _answer(past(self._native).flush)
        return none

    def lock(self) -> NoneClass:
        _answer(past(self._native).lock)
        return none

    def unlock(self) -> NoneClass:
        _answer(past(self._native).unlock)
        return none

    def close(self) -> NoneClass:
        _answer(past(self._native).close)
        return none

    def __enter__(self) -> Self:
        # Locked while the block runs, as Python's is from 3.15 on.
        _answer(self._native.lock)
        return self

    def __exit__(self, *_exc: object) -> None:
        _answer(self._native.close)

    def __str__(self) -> str:
        return f"<{type(self).__name__} {self._native._path!r}>"


class _SingleFile(BaseMailbox, name="Mailbox"):
    """What `mbox` and `MMDF` share: a `From ` line before each message."""

    __slots__ = ()

    def get_string(self, key: object, from_: Flag = None) -> Str:
        native = self._key(key, "get_string")
        try:
            return Str(
                _answer(
                    past(self._native).get_string, native, _unwrap_bool(from_, False)
                )
            )
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, native) from None

    def get_bytes(self, key: object, from_: Flag = None) -> Bytes:
        native = self._key(key, "get_bytes")
        try:
            return Bytes(
                _answer(
                    past(self._native).get_bytes, native, _unwrap_bool(from_, False)
                )
            )
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, native) from None


@final
class Mbox(_SingleFile, name="mbox"):
    """Python's `mailbox.mbox`: `Mailbox.mbox("inbox")`, one file of messages."""

    __slots__ = ()

    _NATIVE: Any = mailbox.mbox


@final
class MMDF(_SingleFile, name="MMDF"):
    """Python's `mailbox.MMDF`: `Mailbox.MMDF("inbox")`."""

    __slots__ = ()

    _NATIVE: Any = mailbox.MMDF


class _Folders(BaseMailbox, name="Mailbox"):
    """What `Maildir` and `MH` share: folders, each a mailbox of the same format."""

    __slots__ = ()

    def _folder(self, native: Any) -> BaseMailbox:  # noqa: ANN401 — a native mailbox
        """A folder, a plain mailbox of the format: Python makes no subclass's."""
        format_ = next(k for k in type(self).__mro__ if k.__module__ == "builtins")
        return cast("type[BaseMailbox]", format_)._of(native)

    def list_folders(self) -> List:
        return List(*(Str(f) for f in _answer(past(self._native).list_folders)))

    def get_folder(self, folder: Str) -> BaseMailbox:
        return self._folder(
            _answer(
                past(self._native).get_folder, _a_str(folder, "get_folder", "folder")
            )
        )

    def add_folder(self, folder: Str) -> BaseMailbox:
        return self._folder(
            _answer(
                past(self._native).add_folder, _a_str(folder, "add_folder", "folder")
            )
        )

    def remove_folder(self, folder: Str) -> NoneClass:
        _answer(
            past(self._native).remove_folder, _a_str(folder, "remove_folder", "folder")
        )
        return none


@final
class Maildir(_Folders, name="Maildir"):
    """Python's `mailbox.Maildir`: `Mailbox.Maildir("mail")`, a message a file.

    Its keys are `str`. A message's flags and info are read and changed by
    key, without reading the message, as in Python.
    """

    __slots__ = ()

    _NATIVE: Any = mailbox.Maildir
    _KEY: type = str

    # Python names this one's folder `dirname`, and the others' `path`.
    def __init__(
        self, dirname: object = None, factory: object = None, create: object = True
    ) -> None:
        super().__init__(dirname, factory, create)

    def _poop_key(self, key: object) -> Object:
        return Str(cast("str", key))

    def clean(self) -> NoneClass:
        _answer(past(self._native).clean)
        return none

    def get_flags(self, key: object) -> Str:
        return Str(self._read(past(self._native).get_flags, key, "get_flags"))

    def get_info(self, key: object) -> Str:
        return Str(self._read(past(self._native).get_info, key, "get_info"))

    def _change(
        self, selector: str, key: object, value: object, role: str
    ) -> NoneClass:
        native = self._key(key, selector)
        text = _a_str(value, selector, role)
        try:
            _answer(getattr(past(self._native), selector), native, text)
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, native) from None
        return none

    def set_flags(self, key: object, flags: Str) -> NoneClass:
        return self._change("set_flags", key, flags, "flags")

    def add_flag(self, key: object, flag: Str) -> NoneClass:
        return self._change("add_flag", key, flag, "flag")

    def remove_flag(self, key: object, flag: Str) -> NoneClass:
        return self._change("remove_flag", key, flag, "flag")

    def set_info(self, key: object, info: Str) -> NoneClass:
        return self._change("set_info", key, info, "info")


@final
class MH(_Folders, name="MH"):
    """Python's `mailbox.MH`: `Mailbox.MH("mail")`, with named sequences."""

    __slots__ = ()

    _NATIVE: Any = mailbox.MH

    def get_sequences(self) -> Dict:
        return to_poop(
            {k: list(v) for k, v in _answer(past(self._native).get_sequences).items()}
        )

    def set_sequences(self, sequences: object) -> NoneClass:
        entries = entries_of(sequences)
        if entries is None:
            raise mirrors.TypeError(
                f"#set_sequences's sequences must be a dict, got {_kind(sequences)}"
            )
        native: dict[str, list[object]] = {}
        for name, keys in entries.items():
            label = _a_str(name, "set_sequences", "sequence name")
            if not isinstance(keys, Iterable):
                raise mirrors.TypeError(
                    "#set_sequences's keys must be a collection of int, got "
                    + _kind(keys)
                )
            native[label] = [self._key(k, "set_sequences") for k in keys]
        _answer(past(self._native).set_sequences, native)
        return none

    def pack(self) -> NoneClass:
        _answer(past(self._native).pack)
        return none


# --- the module ----------------------------------------------------------------


@final
class Mailbox(Object, name="Mailbox"):
    """Python's `mailbox`, as a class: `Mailbox.mbox("inbox")`.

    Every name in Python 3.15's `mailbox.__all__` but `Babyl` and
    `BabylMessage`, which cannot read back a message they wrote (ADR 183).
    `tests/test_types/test_mailbox.py` holds the class to it, so a name a later
    Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    Mailbox = BaseMailbox
    mbox = Mbox
    Maildir = Maildir
    MH = MH
    MMDF = MMDF
    Message = MailboxMessage
    MaildirMessage = MaildirMessage
    mboxMessage = MboxMessage
    MHMessage = MHMessage
    MMDFMessage = MMDFMessage
    Error = Error
    NoSuchMailboxError = NoSuchMailboxError
    NotEmptyError = NotEmptyError
    ExternalClashError = ExternalClashError
    FormatError = FormatError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Mailbox has no instances — send its types to the class, "
            'as in Mailbox.mbox("inbox")'
        )
