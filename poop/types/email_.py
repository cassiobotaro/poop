"""`Email`, the injected class that mirrors Python's `email` package.

`doc/adr/0145-email-is-an-injected-class-mirroring-the-email-package.md`:
`email`'s own functions are messages of `Email`, and its submodules are
attributes, as in Python: `Email.message.EmailMessage`, `Email.parser`,
`Email.policy.default`, `Email.utils.formataddr`, `Email.errors`. A message
is a POOP type that answers the methods of Python's `Message`,
`MIMEPart` and `EmailMessage`; a policy answers its settings as attributes
(ADR 114). Nothing here sends a message: `smtplib` is not mirrored.
"""

import email
import email.errors
import email.message
import email.parser
import email.policy
import email.utils
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._bridge import to_poop, to_python
from poop.types._iterable_mixin import _IterableMixin
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types._wrappers import Wrappers
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.datetime_ import DateTime
from poop.types.exceptions import PoopExcMeta, module_mirror
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass

    type Flag = Boolean | NoneClass | None

# Gradual on purpose: typeshed types `email` around `str` and its own message
# classes, and what a POOP value holds is known only when it runs.
_email: Any = email
_utils: Any = email.utils

# `email.errors`' exceptions, reached as `Email.errors.MessageError`, … only.
MessageError = module_mirror(email.errors.MessageError, "Exception")
MessageParseError = module_mirror(email.errors.MessageParseError, MessageError)
HeaderParseError = module_mirror(email.errors.HeaderParseError, MessageParseError)
BoundaryError = module_mirror(email.errors.BoundaryError, MessageParseError)
MultipartConversionError = module_mirror(
    email.errors.MultipartConversionError, MessageError
)
CharsetError = module_mirror(email.errors.CharsetError, MessageError)
HeaderWriteError = module_mirror(email.errors.HeaderWriteError, MessageError)
# A defect is raised only under a policy with `raise_on_defect`; every kind
# of defect is raised as this one mirror, with its own sentence.
MessageDefect = module_mirror(email.errors.MessageDefect, "ValueError")

_NATIVE_ERRORS: tuple[tuple[type[Exception], type[Exception]], ...] = (
    (email.errors.HeaderParseError, HeaderParseError),
    (email.errors.BoundaryError, BoundaryError),
    (email.errors.MultipartConversionError, MultipartConversionError),
    (email.errors.MessageParseError, MessageParseError),
    (email.errors.CharsetError, CharsetError),
    (email.errors.HeaderWriteError, HeaderWriteError),
    (email.errors.MessageError, MessageError),
    (email.errors.MessageDefect, MessageDefect),
    (KeyError, mirrors.KeyError),
    (IndexError, mirrors.IndexError),
    (TypeError, mirrors.TypeError),
    (ValueError, mirrors.ValueError),
    (LookupError, mirrors.LookupError),
)


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with a refusal of `email`'s raised as its mirror.

    `email`'s sentences (`There may be at most 1 To headers in a message`,
    `Header values may not contain linefeed or carriage return characters`)
    name no construct POOP forbids, so they pass through unchanged (ADR 38). A
    POOP exception passes through untouched.
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        for native, mirror in _NATIVE_ERRORS:
            if isinstance(exc, native):
                raise mirror(str(exc)) from None
        raise


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _a_str(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _a_bytes(value: object, selector: str, role: str) -> bytes:
    raw = _faithful(value)
    if isinstance(raw, bytes | bytearray):
        return bytes(raw)
    raise mirrors.TypeError(f"#{selector}'s {role} must be a bytes, got {_kind(value)}")


def _native(value: object) -> Any:  # noqa: ANN401 — whatever `email` takes
    """The Python value behind a POOP argument: a message, a policy, a value."""
    if _is_absent(value):
        return None
    if isinstance(value, Message):
        return value._native
    if isinstance(value, Policy):
        return value._native
    if isinstance(value, DateTime):
        return value._value
    if isinstance(value, (List, Tuple)):
        return type(to_python(value))(_native(v) for v in value)
    return to_python(value)


def _poop(value: object) -> Any:  # noqa: ANN401 — whatever `email` answered
    """A value `email` answered, as POOP's."""
    if isinstance(value, email.message.Message):
        return Message._of(value)
    if isinstance(value, email.policy.Policy):
        return Policy._of(value)
    if isinstance(value, str):
        # A header object is a `str` with extra attributes; its text is kept.
        return Str(str(value))
    if isinstance(value, list | tuple):
        items = [_poop(v) for v in value]
        return List(*items) if isinstance(value, list) else Tuple(*items)
    return to_poop(value)


def _policy(value: object, selector: str) -> Any:  # noqa: ANN401 — a native policy
    if isinstance(value, Policy):
        return value._native
    raise mirrors.TypeError(
        f"#{selector}'s policy must be a policy, got {_kind(value)}"
    )


def _policy_kw(value: object, selector: str) -> dict[str, Any]:
    """`policy=` as a keyword to pass on: left out when absent."""
    return {} if _is_absent(value) else {"policy": _policy(value, selector)}


def _a_file(value: object, selector: str) -> Any:  # noqa: ANN401 — the native file
    if isinstance(value, File):
        return value._file
    raise mirrors.TypeError(f"#{selector}'s fp must be a file, got {_kind(value)}")


class _Adapted:
    """What `email` holds for a program's callable or object: it shows as the
    program's own."""

    __slots__ = ("_wrapped",)

    def __init__(self, wrapped: Any) -> None:  # noqa: ANN401 — the program's
        self._wrapped = wrapped

    def __repr__(self) -> str:
        return repr(self._wrapped)


class _CalledBack(_Adapted):
    """A program's `header_factory` or `message_factory`, as `email` calls it:
    handed POOP values, its answer handed back as Python's (ADR 243)."""

    __slots__ = ()

    def __call__(self, *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — for `email`
        answered = self._wrapped(
            *(_poop(a) for a in args), **{k: _poop(v) for k, v in kwargs.items()}
        )
        return _native(answered)


class _ContentManager(_Adapted):
    """A program's content manager, as `email` calls one: each message handed
    as a POOP message, each value as POOP's, and `get_content`'s answer handed
    back as Python's (ADR 243)."""

    __slots__ = ()

    def get_content(self, msg: Any, *args: object, **kw: object) -> Any:  # noqa: ANN401 — for `email`
        answered = self._wrapped.get_content(
            Message._of(msg),
            *(_poop(a) for a in args),
            **{k: _poop(v) for k, v in kw.items()},
        )
        return _native(answered)

    def set_content(self, msg: Any, obj: object, *args: object, **kw: object) -> None:  # noqa: ANN401 — for `email`
        self._wrapped.set_content(
            Message._of(msg),
            _poop(obj),
            *(_poop(a) for a in args),
            **{k: _poop(v) for k, v in kw.items()},
        )


# What `email` calls back on, among the keywords a program hands it.
_CALLBACKS = {"header_factory": _CalledBack, "message_factory": _CalledBack}


def _natives(kwargs: dict[str, object]) -> dict[str, Any]:
    natives: dict[str, Any] = {}
    for key, value in kwargs.items():
        if key == "content_manager" and not _is_absent(value):
            natives[key] = _ContentManager(value)
        elif key in _CALLBACKS and not _is_absent(value):
            natives[key] = _CALLBACKS[key](value)
        else:
            natives[key] = _native(value)
    return natives


# --- messages ------------------------------------------------------------------


@final
class MessageIterator(_IteratorBase[Any], name="message_iterator"):
    """What `walk`, `iter_parts` and `iter_attachments` answer: messages, in order."""

    __slots__ = ()


_MESSAGES: Wrappers[Message] = Wrappers()


class Message(_IterableMixin[Object], Object, name="Message"):
    """Python's `email.message.Message`: what a `compat32` parser answers.

    Its headers are its collection, as in Python: `m.at("Subject")` is
    `m["Subject"]`, `m.at_put("To", …)` adds a header as `m["To"] = …` does,
    and the collection messages walk the header names.
    """

    __slots__ = ("__weakref__", "_native")

    _native: Any

    _NATIVE: Any = email.message.Message

    def __init__(self, policy: object = None) -> None:
        if _is_absent(policy):
            self._native = self._NATIVE()
        else:
            self._native = self._NATIVE(policy=_policy(policy, type(self).__name__))
        _MESSAGES.keep(self._native, self)

    @staticmethod
    def _of(native: Any) -> Message:  # noqa: ANN401 — any native message
        cls: type[Message] = Message
        if isinstance(native, email.message.EmailMessage):
            cls = EmailMessage
        elif isinstance(native, email.message.MIMEPart):
            cls = MIMEPart

        def build() -> Message:
            message = object.__new__(cls)
            message._native = native
            return message

        return _MESSAGES.of(native, build)

    def __iter__(self) -> Iterator[Object]:
        return (Str(k) for k in self._native)

    # --- attributes, as Python's are ---

    @property
    def policy(self) -> Policy:
        return Policy._of(self._native.policy)

    @policy.setter
    def policy(self, value: object) -> None:
        self._native.policy = _policy(value, "Message")

    @property
    def preamble(self) -> object:
        return _poop(self._native.preamble)

    @preamble.setter
    def preamble(self, value: object) -> None:
        self._native.preamble = _native(value)

    @property
    def epilogue(self) -> object:
        return _poop(self._native.epilogue)

    @epilogue.setter
    def epilogue(self, value: object) -> None:
        self._native.epilogue = _native(value)

    @property
    def defects(self) -> List:
        return List(*(Str(str(d) or type(d).__name__) for d in self._native.defects))

    # --- the headers, as a collection ---

    def len(self) -> Int:
        return Int(len(self._native))

    def at(self, name: Str) -> object:
        return _poop(self._native[_a_str(name, "at", "name")])

    def at_put(self, name: Str, val: object) -> Message:
        _answer(self._native.__setitem__, _a_str(name, "at_put", "name"), _native(val))
        return self

    def __delitem__(self, name: object) -> None:
        del self._native[_a_str(name, "delitem", "name")]

    def pop(self, name: Str, failobj: object = None) -> object:
        """`del msg[name]`, which `no_subscript` refuses and names `pop` for.

        Every header under `name` goes, as `del` removes them all, and the
        answer is what `get(name, failobj)` read first. A name the message
        does not hold answers `failobj` and removes nothing, as `del` is
        silent about it (`doc/adr/0282-an-email-message-answers-pop.md`).
        """
        header = _a_str(name, "pop", "name")
        found = self.get(name, failobj)
        del self._native[header]
        return found

    def includes(self, name: object) -> Boolean:
        raw = _faithful(name)
        return to_boolean(isinstance(raw, str) and raw in self._native)

    # --- Python's methods ---

    def keys(self) -> List:
        return _poop(self._native.keys())

    def values(self) -> List:
        return _poop(self._native.values())

    def items(self) -> List:
        return _poop(self._native.items())

    def raw_items(self) -> List:
        return List(*(Tuple(Str(k), _poop(v)) for k, v in self._native.raw_items()))

    def get(self, name: Str, failobj: object = None) -> object:
        found = self._native.get(_a_str(name, "get", "name"))
        if found is None:
            return none if _is_absent(failobj) else failobj
        return _poop(found)

    def get_all(self, name: Str, failobj: object = None) -> object:
        found = self._native.get_all(_a_str(name, "get_all", "name"))
        if found is None:
            return none if _is_absent(failobj) else failobj
        return _poop(found)

    def add_header(self, _name: Str, _value: object, **_params: object) -> NoneClass:
        _answer(
            self._native.add_header,
            _a_str(_name, "add_header", "name"),
            _native(_value),
            **_natives(_params),
        )
        return none

    def replace_header(self, _name: Str, _value: object) -> NoneClass:
        _answer(
            self._native.replace_header,
            _a_str(_name, "replace_header", "name"),
            _native(_value),
        )
        return none

    def get_content_type(self) -> Str:
        return Str(self._native.get_content_type())

    def get_content_maintype(self) -> Str:
        return Str(self._native.get_content_maintype())

    def get_content_subtype(self) -> Str:
        return Str(self._native.get_content_subtype())

    def get_default_type(self) -> Str:
        return Str(self._native.get_default_type())

    def set_default_type(self, ctype: Str) -> NoneClass:
        self._native.set_default_type(_a_str(ctype, "set_default_type", "ctype"))
        return none

    def get_params(
        self, failobj: object = None, header: object = None, unquote: Flag = None
    ) -> object:
        found = self._native.get_params(
            None,
            "content-type"
            if _is_absent(header)
            else _a_str(header, "get_params", "header"),
            _unwrap_bool(unquote, True),
        )
        if found is None:
            return none if _is_absent(failobj) else failobj
        return _poop(found)

    def get_param(
        self,
        param: Str,
        failobj: object = None,
        header: object = None,
        unquote: Flag = None,
    ) -> object:
        found = self._native.get_param(
            _a_str(param, "get_param", "param"),
            None,
            "content-type"
            if _is_absent(header)
            else _a_str(header, "get_param", "header"),
            _unwrap_bool(unquote, True),
        )
        if found is None:
            return none if _is_absent(failobj) else failobj
        return _poop(found)

    def set_param(self, param: Str, value: object, **kwargs: object) -> NoneClass:
        _answer(
            self._native.set_param,
            _a_str(param, "set_param", "param"),
            _native(value),
            **_natives(kwargs),
        )
        return none

    def del_param(self, param: Str, **kwargs: object) -> NoneClass:
        _answer(
            self._native.del_param,
            _a_str(param, "del_param", "param"),
            **_natives(kwargs),
        )
        return none

    def set_type(self, type: Str, **kwargs: object) -> NoneClass:  # noqa: A002 — Python's name
        _answer(
            self._native.set_type, _a_str(type, "set_type", "type"), **_natives(kwargs)
        )
        return none

    def _fallback(self, found: object, failobj: object) -> object:
        if found is None:
            return none if _is_absent(failobj) else failobj
        return _poop(found)

    def get_filename(self, failobj: object = None) -> object:
        return self._fallback(self._native.get_filename(), failobj)

    def get_boundary(self, failobj: object = None) -> object:
        return self._fallback(self._native.get_boundary(), failobj)

    def set_boundary(self, boundary: Str) -> NoneClass:
        _answer(self._native.set_boundary, _a_str(boundary, "set_boundary", "boundary"))
        return none

    def get_content_charset(self, failobj: object = None) -> object:
        return self._fallback(self._native.get_content_charset(), failobj)

    def get_charsets(self, failobj: object = None) -> List:
        fill = cast("Object", none if _is_absent(failobj) else failobj)
        return List(
            *(fill if c is None else Str(c) for c in self._native.get_charsets())
        )

    def get_content_disposition(self) -> Str | NoneClass:
        return _poop(self._native.get_content_disposition())

    def is_multipart(self) -> Boolean:
        return to_boolean(self._native.is_multipart())

    def walk(self) -> MessageIterator:
        return MessageIterator(Message._of(part) for part in self._native.walk())

    def get_payload(self, i: object = None, decode: Flag = None) -> object:
        index = None if _is_absent(i) else an_int(i, "get_payload", "i")
        try:
            payload = self._native.get_payload(index, _unwrap_bool(decode, False))
        except IndexError as caught:
            reraise_programs_own(caught)
            parts = len(self._native.get_payload())
            raise mirrors.IndexError(
                f"#get_payload's i is {index}, but the message has {parts} parts"
            ) from None
        except TypeError as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(str(exc)) from None
        return _poop(payload)

    def set_payload(self, payload: object, charset: object = None) -> NoneClass:
        _answer(self._native.set_payload, _native(payload), _native(charset))
        return none

    def attach(self, payload: object) -> NoneClass:
        if not isinstance(payload, Message):
            raise mirrors.TypeError(
                f"#attach's payload must be a message, got {_kind(payload)}"
            )
        _answer(self._native.attach, payload._native)
        return none

    def get_unixfrom(self) -> Str | NoneClass:
        return _poop(self._native.get_unixfrom())

    def set_unixfrom(self, unixfrom: object) -> NoneClass:
        self._native.set_unixfrom(_native(unixfrom))
        return none

    def as_string(
        self,
        unixfrom: Flag = None,
        maxheaderlen: object = None,
        policy: object = None,
    ) -> Str:
        kwargs: dict[str, Any] = {"unixfrom": _unwrap_bool(unixfrom, False)}
        if not _is_absent(maxheaderlen):
            kwargs["maxheaderlen"] = _native(maxheaderlen)
        if not _is_absent(policy):
            kwargs["policy"] = _policy(policy, "as_string")
        return Str(_answer(self._native.as_string, **kwargs))

    def as_bytes(self, unixfrom: Flag = None, policy: object = None) -> Bytes:
        return Bytes(
            _answer(
                self._native.as_bytes,
                unixfrom=_unwrap_bool(unixfrom, False),
                policy=None if _is_absent(policy) else _policy(policy, "as_bytes"),
            )
        )

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Message):
            return unequal(other)
        return to_boolean(other._native is self._native)

    def __hash__(self) -> int:
        return id(self._native)

    def __str__(self) -> str:
        return str(_answer(self._native.as_string))


class MIMEPart(Message, name="MIMEPart"):
    """Python's `email.message.MIMEPart`: a part that manages its own content."""

    __slots__ = ()

    _NATIVE: Any = email.message.MIMEPart

    def _content(
        self, args: tuple[object, ...], kwargs: dict[str, object]
    ) -> tuple[list[Any], dict[str, Any]]:
        return [_native(a) for a in args], _natives(kwargs)

    def get_body(self, preferencelist: object = None) -> Message | NoneClass:
        prefs: tuple[str, ...] = ("related", "html", "plain")
        if not _is_absent(preferencelist):
            if not isinstance(preferencelist, _IterableMixin):
                raise mirrors.TypeError(
                    "#get_body's preferencelist must be a collection, got "
                    + _kind(preferencelist)
                )
            prefs = tuple(_a_str(p, "get_body", "preference") for p in preferencelist)
        return _poop(_answer(self._native.get_body, prefs))

    def iter_attachments(self) -> MessageIterator:
        return MessageIterator(
            Message._of(p) for p in _answer(self._native.iter_attachments)
        )

    def iter_parts(self) -> MessageIterator:
        return MessageIterator(Message._of(p) for p in _answer(self._native.iter_parts))

    def get_content(self, *args: object, **kwargs: object) -> object:
        natives, options = self._content(args, kwargs)
        return _poop(_answer(self._native.get_content, *natives, **options))

    def set_content(self, *args: object, **kwargs: object) -> NoneClass:
        natives, options = self._content(args, kwargs)
        _answer(self._native.set_content, *natives, **options)
        return none

    def make_related(self, boundary: object = None) -> NoneClass:
        _answer(self._native.make_related, _native(boundary))
        return none

    def make_alternative(self, boundary: object = None) -> NoneClass:
        _answer(self._native.make_alternative, _native(boundary))
        return none

    def make_mixed(self, boundary: object = None) -> NoneClass:
        _answer(self._native.make_mixed, _native(boundary))
        return none

    def add_related(self, *args: object, **kwargs: object) -> NoneClass:
        natives, options = self._content(args, kwargs)
        _answer(self._native.add_related, *natives, **options)
        return none

    def add_alternative(self, *args: object, **kwargs: object) -> NoneClass:
        natives, options = self._content(args, kwargs)
        _answer(self._native.add_alternative, *natives, **options)
        return none

    def add_attachment(self, *args: object, **kwargs: object) -> NoneClass:
        natives, options = self._content(args, kwargs)
        _answer(self._native.add_attachment, *natives, **options)
        return none

    def clear(self) -> NoneClass:
        self._native.clear()
        return none

    def clear_content(self) -> NoneClass:
        self._native.clear_content()
        return none

    def is_attachment(self) -> Boolean:
        return to_boolean(self._native.is_attachment())


@final
class EmailMessage(MIMEPart, name="EmailMessage"):
    """Python's `email.message.EmailMessage`: `Email.message.EmailMessage()`.

    Built with the `default` policy unless another is given, as in Python.
    """

    __slots__ = ()

    _NATIVE: Any = email.message.EmailMessage


# --- policies ------------------------------------------------------------------

# A policy's settings, each a read-only attribute, as Python's are.
_SETTINGS = (
    "max_line_length",
    "linesep",
    "cte_type",
    "raise_on_defect",
    "mangle_from_",
    "verify_generated_headers",
    "utf8",
    "refold_source",
)


def _setting(name: str) -> property:
    def read(self: Policy) -> object:
        return _poop(getattr(self._native, name))

    return property(read)


class Policy(Object, name="Policy"):
    """A policy, Python's `email.policy` object: `Email.policy.default`.

    Its settings are read-only attributes, as in Python
    (`Email.policy.SMTP.linesep`); `clone` answers a copy with some changed.
    """

    __slots__ = ("_native",)

    _native: Any

    _NATIVE: Any = None

    def __init__(self, **kwargs: object) -> None:
        if self._NATIVE is None:
            raise mirrors.TypeError(
                "Policy has no instances — clone one, as in "
                "Email.policy.default.clone(max_line_length=100)"
            )
        self._native = _answer(self._NATIVE, **_natives(kwargs))

    @staticmethod
    def _of(native: Any) -> Policy:  # noqa: ANN401 — a native policy
        cls: type[Policy] = Policy
        if isinstance(native, email.policy.EmailPolicy):
            cls = EmailPolicy
        elif isinstance(  # pragma: no branch — every native policy is one of the two
            native, email.policy.Compat32
        ):
            cls = Compat32
        policy = object.__new__(cls)
        policy._native = native
        return policy

    for _name in _SETTINGS:
        locals()[_name] = _setting(_name)
    del _name

    def clone(self, **kwargs: object) -> Policy:
        return Policy._of(_answer(self._native.clone, **_natives(kwargs)))

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Policy):
            return unequal(other)
        return to_boolean(other._native == self._native)

    def __hash__(self) -> int:
        return hash(id(self._native))

    def __str__(self) -> str:
        return repr(self._native)


@final
class EmailPolicy(Policy, name="EmailPolicy"):
    """Python's `email.policy.EmailPolicy`, the policy `EmailMessage` uses."""

    __slots__ = ()

    _NATIVE: Any = email.policy.EmailPolicy


@final
class Compat32(Policy, name="Compat32"):
    """Python's `email.policy.Compat32`, the policy of Python 3.2's `email`."""

    __slots__ = ()

    _NATIVE: Any = email.policy.Compat32


# --- parsers -------------------------------------------------------------------


class Parser(Object, name="Parser"):
    """Python's `email.parser.Parser`: `Email.parser.Parser(policy=…)`.

    `compat32` is its default policy, as in Python, so it answers a `Message`;
    `policy=Email.policy.default` answers an `EmailMessage`.
    """

    __slots__ = ("_native",)

    _native: Any

    _NATIVE: Any = email.parser.Parser

    def __init__(self, *, policy: object = None) -> None:
        self._native = self._NATIVE(**_policy_kw(policy, type(self).__name__))

    def parse(self, fp: File, headersonly: Flag = None) -> Message:
        return Message._of(
            _answer(
                self._native.parse,
                _a_file(fp, "parse"),
                _unwrap_bool(headersonly, False),
            )
        )

    def parsestr(self, text: Str, headersonly: Flag = None) -> Message:
        return Message._of(
            _answer(
                self._native.parsestr,
                _a_str(text, "parsestr", "text"),
                _unwrap_bool(headersonly, False),
            )
        )


@final
class HeaderParser(Parser, name="HeaderParser"):
    """Python's `email.parser.HeaderParser`: a `Parser` that reads headers only."""

    __slots__ = ()

    _NATIVE: Any = email.parser.HeaderParser


class BytesParser(Object, name="BytesParser"):
    """Python's `email.parser.BytesParser`: a `Parser` over `bytes`."""

    __slots__ = ("_native",)

    _native: Any

    _NATIVE: Any = email.parser.BytesParser

    def __init__(self, *, policy: object = None) -> None:
        self._native = self._NATIVE(**_policy_kw(policy, type(self).__name__))

    def parse(self, fp: File, headersonly: Flag = None) -> Message:
        return Message._of(
            _answer(
                self._native.parse,
                _a_file(fp, "parse"),
                _unwrap_bool(headersonly, False),
            )
        )

    def parsebytes(self, text: Bytes, headersonly: Flag = None) -> Message:
        return Message._of(
            _answer(
                self._native.parsebytes,
                _a_bytes(text, "parsebytes", "text"),
                _unwrap_bool(headersonly, False),
            )
        )


@final
class BytesHeaderParser(BytesParser, name="BytesHeaderParser"):
    """Python's `email.parser.BytesHeaderParser`: headers only, over `bytes`."""

    __slots__ = ()

    _NATIVE: Any = email.parser.BytesHeaderParser


# --- the submodules -------------------------------------------------------------


class _Submodule(Object, name="module"):
    """A submodule of `email`, reached as an attribute of `Email`."""

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            f"{cls.__name__} has no instances — it is a module of Email, "
            'as in Email.utils.parseaddr("Ana <ana@example.com>")'
        )


@final
class MessageModule(_Submodule, name="email.message"):
    """`email.message`: the message types."""

    __slots__ = ()

    Message = Message
    MIMEPart = MIMEPart
    EmailMessage = EmailMessage


@final
class ParserModule(_Submodule, name="email.parser"):
    """`email.parser`: the parsers, but the incremental `FeedParser`s."""

    __slots__ = ()

    Parser = Parser
    HeaderParser = HeaderParser
    BytesParser = BytesParser
    BytesHeaderParser = BytesHeaderParser


@final
class PolicyModule(_Submodule, name="email.policy"):
    """`email.policy`: the policy types and the six ready-made policies."""

    __slots__ = ()

    Policy = Policy
    EmailPolicy = EmailPolicy
    Compat32 = Compat32
    default = EmailPolicy._of(email.policy.default)
    SMTP = EmailPolicy._of(email.policy.SMTP)
    SMTPUTF8 = EmailPolicy._of(email.policy.SMTPUTF8)
    HTTP = EmailPolicy._of(email.policy.HTTP)
    strict = EmailPolicy._of(email.policy.strict)
    compat32 = Compat32._of(email.policy.compat32)


@final
class ErrorsModule(_Submodule, name="email.errors"):
    """`email.errors`: the exceptions `email` raises."""

    __slots__ = ()

    MessageError = MessageError
    MessageParseError = MessageParseError
    HeaderParseError = HeaderParseError
    BoundaryError = BoundaryError
    MultipartConversionError = MultipartConversionError
    CharsetError = CharsetError
    HeaderWriteError = HeaderWriteError
    MessageDefect = MessageDefect


def _a_pair(value: object, selector: str) -> tuple[Any, ...]:
    if isinstance(value, (Tuple, List)):
        return tuple(_native(v) for v in value)
    raise mirrors.TypeError(f"#{selector}'s pair must be a tuple, got {_kind(value)}")


@final
class UtilsModule(_Submodule, name="email.utils"):
    """`email.utils`: addresses, dates and RFC 2231 parameters."""

    __slots__ = ()

    @staticmethod
    def formataddr(pair: Tuple, charset: object = None) -> Str:
        return Str(
            _answer(
                _utils.formataddr,
                _a_pair(pair, "formataddr"),
                "utf-8" if _is_absent(charset) else _native(charset),
            )
        )

    @staticmethod
    def parseaddr(addr: Str, *, strict: Flag = None) -> Tuple:
        return _poop(
            _answer(
                _utils.parseaddr,
                _a_str(addr, "parseaddr", "addr"),
                strict=_unwrap_bool(strict, True),
            )
        )

    @staticmethod
    def getaddresses(fieldvalues: object, *, strict: Flag = None) -> List:
        if not isinstance(fieldvalues, _IterableMixin):
            raise mirrors.TypeError(
                f"#getaddresses's fieldvalues must be a collection, got {_kind(fieldvalues)}"
            )
        values = [_a_str(v, "getaddresses", "field value") for v in fieldvalues]
        return _poop(
            _answer(_utils.getaddresses, values, strict=_unwrap_bool(strict, True))
        )

    @staticmethod
    def formatdate(
        timeval: object = None, localtime: Flag = None, usegmt: Flag = None
    ) -> Str:
        return Str(
            _answer(
                _utils.formatdate,
                _native(timeval),
                _unwrap_bool(localtime, False),
                _unwrap_bool(usegmt, False),
            )
        )

    @staticmethod
    def format_datetime(dt: DateTime, usegmt: Flag = None) -> Str:
        if not isinstance(dt, DateTime):
            raise mirrors.TypeError(
                f"#format_datetime's dt must be a DateTime, got {_kind(dt)}"
            )
        return Str(
            _answer(_utils.format_datetime, dt._value, _unwrap_bool(usegmt, False))
        )

    @staticmethod
    def parsedate_to_datetime(data: Str) -> DateTime:
        native = _answer(
            _utils.parsedate_to_datetime, _a_str(data, "parsedate_to_datetime", "data")
        )
        return DateTime._of(native)

    @staticmethod
    def parsedate(data: Str) -> Tuple | NoneClass:
        return _poop(_answer(_utils.parsedate, _a_str(data, "parsedate", "data")))

    @staticmethod
    def parsedate_tz(data: Str) -> Tuple | NoneClass:
        return _poop(_answer(_utils.parsedate_tz, _a_str(data, "parsedate_tz", "data")))

    @staticmethod
    def mktime_tz(data: Tuple) -> Int:
        return Int(_answer(_utils.mktime_tz, _a_pair(data, "mktime_tz")))

    @staticmethod
    def localtime(dt: object = None) -> DateTime:
        native = None
        if not _is_absent(dt):
            if not isinstance(dt, DateTime):
                raise mirrors.TypeError(
                    f"#localtime's dt must be a DateTime, got {_kind(dt)}"
                )
            native = dt._value
        return DateTime._of(_answer(_utils.localtime, native))

    @staticmethod
    def make_msgid(idstring: object = None, domain: object = None) -> Str:
        return Str(_answer(_utils.make_msgid, _native(idstring), _native(domain)))

    @staticmethod
    def unquote(str: Str) -> Str:  # noqa: A002 — Python's name
        return Str(_utils.unquote(_a_str(str, "unquote", "str")))

    @staticmethod
    def decode_rfc2231(s: Str) -> Tuple:
        return _poop(_answer(_utils.decode_rfc2231, _a_str(s, "decode_rfc2231", "s")))

    @staticmethod
    def encode_rfc2231(s: Str, charset: object = None, language: object = None) -> Str:
        return Str(
            _answer(
                _utils.encode_rfc2231,
                _a_str(s, "encode_rfc2231", "s"),
                _native(charset),
                _native(language),
            )
        )

    @staticmethod
    def collapse_rfc2231_value(
        value: object, errors: object = None, fallback_charset: object = None
    ) -> Str:
        return Str(
            _answer(
                _utils.collapse_rfc2231_value,
                _native(value),
                "replace" if _is_absent(errors) else _native(errors),
                "us-ascii"
                if _is_absent(fallback_charset)
                else _native(fallback_charset),
            )
        )

    @staticmethod
    def decode_params(params: object) -> List:
        return _poop(_answer(_utils.decode_params, _native(params)))


# --- the package ------------------------------------------------------------------


@final
class Email(Object, name="Email"):
    """Python's `email`, as a class: `Email.message_from_string(text)`.

    Its functions are messages; `message`, `parser`, `policy`, `utils` and
    `errors` are its submodules, as attributes. `tests/test_types/test_email.py`
    holds each to Python's `__all__`, less what is left out on purpose.
    """

    __slots__ = ()

    message = MessageModule
    parser = ParserModule
    policy = PolicyModule
    utils = UtilsModule
    errors = ErrorsModule

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Email has no instances — send its functions to the class, "
            "as in Email.message_from_string(text)"
        )

    @staticmethod
    def message_from_string(s: Str, *, policy: object = None) -> Message:
        return Message._of(
            _answer(
                _email.message_from_string,
                _a_str(s, "message_from_string", "s"),
                **_policy_kw(policy, "message_from_string"),
            )
        )

    @staticmethod
    def message_from_bytes(s: Bytes, *, policy: object = None) -> Message:
        return Message._of(
            _answer(
                _email.message_from_bytes,
                _a_bytes(s, "message_from_bytes", "s"),
                **_policy_kw(policy, "message_from_bytes"),
            )
        )

    @staticmethod
    def message_from_file(fp: File, *, policy: object = None) -> Message:
        return Message._of(
            _answer(
                _email.message_from_file,
                _a_file(fp, "message_from_file"),
                **_policy_kw(policy, "message_from_file"),
            )
        )

    @staticmethod
    def message_from_binary_file(fp: File, *, policy: object = None) -> Message:
        return Message._of(
            _answer(
                _email.message_from_binary_file,
                _a_file(fp, "message_from_binary_file"),
                **_policy_kw(policy, "message_from_binary_file"),
            )
        )
