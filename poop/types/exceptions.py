"""POOP's exception hierarchy — the class side of `Try` and `raise_`.

`Try.except_(ValueError, handler)` and `ValueError.raise_("msg")` take a POOP
class, not a native CPython one, so POOP's own substitutes for two forbidden
constructs hand a program no raw primitive. Python 3.15 has 72 builtin
exceptions. What a program can reach is the table below
(`doc/adr/0034-only-the-exceptions-poop-can-reach-are-mirrored.md`), and the
`Warning` tree whole, since a program reaches each class of it by warning with
it (`doc/adr/0191-warnings-is-an-injected-class-mirroring-the-warnings-module.md`).

`BaseException` is mirrored as the one root, as in CPython's tree
(`doc/adr/0294-baseexception-and-unboundlocalerror-are-mirrored-and-ioerror-names-oserror.md`).
`SystemExit` and `KeyboardInterrupt` are mirrored under it, outside
`Exception`, as in CPython's tree: `exit()` raises the one, Ctrl-C the other
(`doc/adr/0219-exit-and-quit-end-the-program-as-python-s-do.md`,
`doc/adr/0236-keyboardinterrupt-is-mirrored-and-reported.md`).

The `Unicode*` family is mirrored under `ValueError`, as in CPython's tree:
`encode` and `decode` raise them with CPython's sentences, and a handler reads
`encoding`, `object`, `start`, `end` and `reason` off a caught one
(`doc/adr/0214-text-is-coded-in-every-encoding-python-has.md`).

No translation layer is needed, which is what makes this cheap: `Try._execute()`
catches `except BaseException` and then matches with `isinstance()` — POOP's own
code, never a Python `except` clause — so a metaclass `__instancecheck__` is
enough for a POOP class to match its native twin. The mirrors subclass that twin
so they stay raisable, which is what `raise_` depends on.

The mirrors are also how POOP raises its *own* diagnostics. A POOP message
carried on a native class is POOP's advice labelled with Python's vocabulary,
so the rule is one line: inside `poop/types/` and
`poop/transformers/`, a failure a program can reach is raised as
`mirrors.TypeError(...)` — each mirror under its own name in `mirrors.py` —
never as the bare builtin. Subclassing keeps it catchable by anything that
caught the native, so the rule costs nothing; `tests/test_mirrored_raises.py`
sweeps both packages for it.
"""

import builtins
from importlib import import_module
from types import FunctionType, MethodType
from typing import TYPE_CHECKING, Any, Literal, Never, cast, get_args

from poop.types._cloak import cloak, cloak_callable
from poop.types._message import article, describe_operand, poop_message
from poop.types._selectors import explain, is_dunder, is_message, not_understood
from poop.types.meta import PoopMeta, class_side, class_side_read_refusal
from poop.types.object import MessageNotUnderstood, Object

# circular: each module below imports exceptions
lazy from poop.types._argument import a_collection, a_text
lazy from poop.types._bridge import to_poop, to_python
lazy from poop.types._taken import positions
lazy from poop.types._unequal import written_by_program
lazy from poop.types._unwrap import _unwrap_bool
lazy from poop.types.block import _count
lazy from poop.types.boolean import to_boolean
lazy from poop.types.error import Error
lazy from poop.types.list import List
lazy from poop.types.none import none
lazy from poop.types.string import Str
lazy from poop.types.tuple import Tuple


class PoopExcMeta(PoopMeta):
    """Matches a POOP exception class against the native one it mirrors."""

    @class_side
    def raise_(cls, /, *args: object, **kwargs: object) -> Never:  # noqa: N805 — a class-side message
        """Signal this error — POOP's substitute for the `raise` statement.

        A real class-side message, not a parse-time rewrite. A rewrite that
        matches a literal uppercase `ast.Name` followed by `.raise_(...)` misses
        every other way of naming the same class — a class bound to a lowercase
        name, one read out of a collection, `e.kind()` inside a handler — and
        each would answer `ValueError does not understand #raise_`, which is
        untrue. As a message it is also listed by `dir()`, so `:methods` shows
        the substitute `no_raise` names
        (`doc/adr/0049-raise-is-a-class-side-message-raise-from-an-instance-one.md`).

        This is an expression, so it works inside a `lambda`, and `**kwargs`
        ride along to an exception whose fields arrive by keyword. The receiver is
        positional-only so that every keyword is the exception's, a field
        named `cls` included.
        """
        raise cls(*args, **kwargs)

    def __instancecheck__(cls, obj: object) -> bool:  # noqa: N805 — a metaclass method
        # `_native` is read from the class's own __dict__, never inherited: a
        # user's `class MyError(Exception)` would otherwise inherit its parent's
        # `_native = Exception` and catch every exception in the program —
        # silent and total. Falling back to normal behaviour makes a user
        # subclass match itself. The obvious alternative, an __init_subclass__
        # setting `_native = cls`, recurses forever: __instancecheck__ would
        # call itself.
        native = cls.__dict__.get("_native")
        if native is None:
            return super().__instancecheck__(obj)
        return isinstance(obj, native)


# The keys `MIRRORS` answers, spelt out so a type checker can hold them: the
# table-shaped readers (`poop_class_of`, the `_at.py` helpers) look a mirror up
# by name, and in a `dict[str, …]` a mistyped key would pass every check and
# fail as a `KeyError` on the error path itself — the least-exercised code there
# is. `test_mirror_names_match_the_hierarchy` keeps this from becoming a second
# list to keep in step with `_HIERARCHY` by hand.
type MirrorName = Literal[
    "BaseException",
    "Exception",
    "ArithmeticError",
    "LookupError",
    "ZeroDivisionError",
    "OverflowError",
    "IndexError",
    "KeyError",
    "AttributeError",
    "NameError",
    "UnboundLocalError",
    "TypeError",
    "ValueError",
    "UnicodeError",
    "UnicodeEncodeError",
    "UnicodeDecodeError",
    "UnicodeTranslateError",
    "RuntimeError",
    "NotImplementedError",
    "RecursionError",
    "AssertionError",
    "StopIteration",
    "StopAsyncIteration",
    "EOFError",
    "ImportError",
    "ModuleNotFoundError",
    "ImportCycleError",
    "MemoryError",
    "BufferError",
    "ReferenceError",
    "OSError",
    "TimeoutError",
    "FileNotFoundError",
    "FileExistsError",
    "PermissionError",
    "IsADirectoryError",
    "NotADirectoryError",
    "BlockingIOError",
    "ChildProcessError",
    "ConnectionError",
    "BrokenPipeError",
    "ConnectionAbortedError",
    "ConnectionRefusedError",
    "ConnectionResetError",
    "InterruptedError",
    "ProcessLookupError",
    "SystemExit",
    "KeyboardInterrupt",
    "Warning",
    "UserWarning",
    "DeprecationWarning",
    "PendingDeprecationWarning",
    "SyntaxWarning",
    "RuntimeWarning",
    "FutureWarning",
    "ImportWarning",
    "UnicodeWarning",
    "BytesWarning",
    "ResourceWarning",
    "EncodingWarning",
    "BaseExceptionGroup",
    "ExceptionGroup",
]
MIRROR_NAMES: tuple[MirrorName, ...] = get_args(MirrorName.__value__)

# Python's other names for `OSError`: `IOError is OSError` and `EnvironmentError
# is OSError` in `builtins`, so a program that names either names the mirror
# (`doc/adr/0294-baseexception-and-unboundlocalerror-are-mirrored-and-ioerror-names-oserror.md`).
MIRROR_ALIASES: dict[str, MirrorName] = {
    "IOError": "OSError",
    "EnvironmentError": "OSError",
}

# (native class, the POOP parent's name) — mirrors Python's own tree, so
# `except_(LookupError, ...)` catches a raw KeyError the way `except` does.
_HIERARCHY: tuple[tuple[type[BaseException], MirrorName | None], ...] = (
    # The root, as in CPython's tree: `except_(BaseException, …)` catches what
    # `except_(Exception, …)` lets through, `exit()` and Ctrl-C included, and
    # a program's own `class Stop(BaseException)` sits beside `SystemExit`
    # (`doc/adr/0294-baseexception-and-unboundlocalerror-are-mirrored-and-ioerror-names-oserror.md`).
    (BaseException, None),
    (Exception, "BaseException"),
    (ArithmeticError, "Exception"),
    (LookupError, "Exception"),
    (ZeroDivisionError, "ArithmeticError"),
    (OverflowError, "ArithmeticError"),
    (IndexError, "LookupError"),
    (KeyError, "LookupError"),
    (AttributeError, "Exception"),
    (NameError, "Exception"),
    # What reading a method's local before its assignment raises: a program
    # meets it, and was told `NameError`.
    (UnboundLocalError, "NameError"),
    (TypeError, "Exception"),
    (ValueError, "Exception"),
    # `encode` and `decode` raise these on text an encoding cannot carry, and
    # an error handler registered with `Codecs.register_error` is handed one.
    (UnicodeError, "ValueError"),
    (UnicodeEncodeError, "UnicodeError"),
    (UnicodeDecodeError, "UnicodeError"),
    (UnicodeTranslateError, "UnicodeError"),
    (RuntimeError, "Exception"),
    (NotImplementedError, "RuntimeError"),
    # Recursion is POOP's substitute for every loop, so this is the most
    # reachable of the lot rather than an exotic one.
    (RecursionError, "RuntimeError"),
    (AssertionError, "Exception"),
    (StopIteration, "Exception"),
    # What an exhausted async generator raises at `anext`, and what a
    # program's own `__anext__` raises to end an `async for`
    # (`doc/adr/0267-an-async-method-that-yields-answers-an-async-generator.md`).
    (StopAsyncIteration, "Exception"),
    # `Str.input` is the one message that reads from outside the program, and
    # end-of-input is the one failure it has. The mirror is what lets a
    # program name what it catches: unmirrored, `EOFError` is not a name a
    # program can write, and `except_(Exception, …)` would report the kind as
    # `Exception`.
    (EOFError, "Exception"),
    # `Pickle.loads` raises the import pair on a class whose module is gone, an
    # allocation too large for the machine raises `MemoryError`, and resizing
    # a buffer something still views raises `BufferError`, as an `Io.BytesIO`
    # does under `getbuffer`. Unmirrored, each reached a handler as
    # `Exception`, a kind no program wrote
    # (`doc/adr/0238-import-memory-and-buffer-errors-are-mirrored.md`).
    (ImportError, "Exception"),
    (ModuleNotFoundError, "ImportError"),
    (ImportCycleError, "ImportError"),
    (MemoryError, "Exception"),
    (BufferError, "Exception"),
    # A `Weakref.proxy` whose object is gone raises it on every message
    # (`doc/adr/0258-weakref-mirrors-python-s-weakref-module.md`).
    (ReferenceError, "Exception"),
    # The `OSError` subtree, whole: a program reaches the disk through `Path`
    # and `Os`, other processes through `Os` and `Subprocess`, and the network
    # through `Urllib` and its neighbours, so each class CPython raises there
    # is one a program meets and names. A caught one answers `errno`,
    # `strerror`, `filename` and `filename2`, as Python's does
    # (`doc/adr/0237-the-oserror-family-is-mirrored-whole.md`).
    (OSError, "Exception"),
    (TimeoutError, "OSError"),
    (FileNotFoundError, "OSError"),
    (FileExistsError, "OSError"),
    (PermissionError, "OSError"),
    (IsADirectoryError, "OSError"),
    (NotADirectoryError, "OSError"),
    (BlockingIOError, "OSError"),
    (ChildProcessError, "OSError"),
    (ConnectionError, "OSError"),
    (BrokenPipeError, "ConnectionError"),
    (ConnectionAbortedError, "ConnectionError"),
    (ConnectionRefusedError, "ConnectionError"),
    (ConnectionResetError, "ConnectionError"),
    (InterruptedError, "OSError"),
    (ProcessLookupError, "OSError"),
    # Under `BaseException`, outside `Exception`, as in CPython: `exit()` and
    # `quit()` raise it, and so does `Argparse` on a usage error or `--help`.
    # `except_(SystemExit, …)` catches it and `e.code` reads the status;
    # uncaught, it ends the program with that status
    # (`doc/adr/0219-exit-and-quit-end-the-program-as-python-s-do.md`).
    (SystemExit, "BaseException"),
    # Under `BaseException`, outside `Exception`, as in CPython: Ctrl-C raises it,
    # through `Signal.default_int_handler`. `except_(KeyboardInterrupt, …)`
    # catches it, so a program tidies up before it stops; uncaught, it is
    # reported with its traceback and ends the program with the status a
    # shell reads for an interrupt
    # (`doc/adr/0236-keyboardinterrupt-is-mirrored-and-reported.md`).
    (KeyboardInterrupt, "BaseException"),
    # The `Warning` tree, whole: `Warnings.warn` takes any of them as its
    # category and a filter names them, and a filter set to "error" raises
    # one, so each is a class a program writes and a handler catches. Built
    # whole rather than by reach, unlike the rest of this table, since a
    # program picks the category it warns with
    # (`doc/adr/0191-warnings-is-an-injected-class-mirroring-the-warnings-module.md`).
    (Warning, "Exception"),
    (UserWarning, "Warning"),
    (DeprecationWarning, "Warning"),
    (PendingDeprecationWarning, "Warning"),
    (SyntaxWarning, "Warning"),
    (RuntimeWarning, "Warning"),
    (FutureWarning, "Warning"),
    (ImportWarning, "Warning"),
    (UnicodeWarning, "Warning"),
    (BytesWarning, "Warning"),
    (ResourceWarning, "Warning"),
    (EncodingWarning, "Warning"),
    # Under `BaseException`, a group and its child, as in CPython's tree, where
    # `ExceptionGroup` derives from both `BaseExceptionGroup` and `Exception`:
    # a program builds a group, raises it, and catches parts of it with
    # `Try.except_star`, Python's `except*`
    # (`doc/adr/0266-exception-groups-are-mirrored-and-try-catches-parts-of-one.md`).
    (BaseExceptionGroup, "BaseException"),
    (ExceptionGroup, "BaseExceptionGroup"),
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass

    # The shape of a mirror, for the checker alone: an exception class whose
    # metaclass is `PoopExcMeta`. Every POOP diagnostic is raised as a mirror
    # (`raise mirrors.TypeError(...)`), so the values have to be
    # raisable, and `e.kind().name()` sends a class-side message to one, so
    # they have to answer the class side too. `_build` makes each one from
    # the metaclass by hand, which is why the shape is stated here rather than
    # by a class statement.
    class Mirror(Exception, Object, metaclass=PoopExcMeta): ...


MIRRORS: dict[MirrorName, type[Mirror]] = {}
NATIVE_TO_POOP: dict[type[BaseException], type[Mirror]] = {}


# Names a mirror inherits from `BaseException` that POOP never designed, mapped
# to the message a reader wanted instead — `None` where there is none.
#
# `PoopMeta` refuses `type.mro` for the same reason: unrefused, it is
# unreachable by reading and reachable by typing (ADR 33,
# `doc/adr/0033-dunder-access-is-banned-by-rule-at-runtime-too-init-only-on-a-super-receiver.md`).
# These need it more: `dir` would list them, so `:methods ValueError` would
# advertise them, and what they answer says they are not POOP's — `args` a raw
# attribute descriptor, `with_traceback` a raw method descriptor, and `add_note`
# a refusal naming `BaseException` and a `'str' object` no program mentioned.
#
# Every one of them is an attribute of an exception *instance* in CPython, which
# is why none means anything on the class — including `obj` and `value`, which
# only two natives carry, and the five `OSError` adds, all of them installed only
# where they exist. A name that points at itself is refused on the class alone: a
# caught or built one answers it (`refused_on_instance`).
_PYTHON_ATTRIBUTES: dict[str, str | None] = {
    "args": "args",
    "add_note": "add_note",
    "with_traceback": None,
    "obj": None,
    "value": "value",
    "errno": "errno",
    "strerror": "strerror",
    "filename": "filename",
    "filename2": "filename2",
    "characters_written": "characters_written",
}


def refused_on_instance(name: str) -> bool:
    """Whether an exception instance refuses `name`, as its class does.

    A name whose refusal points at itself is one the instance answers.
    """
    return name in _PYTHON_ATTRIBUTES and _PYTHON_ATTRIBUTES[name] != name


def _refuse_python_attribute(cls: type, name: str, instead: str | None) -> Never:
    """Refuse a name a mirror inherited from `BaseException`.

    The shape `_refuse_native` uses for `mro` and `register`, with the pointer
    aimed one receiver over: these are instance attributes, so the message a
    reader wanted is answered by the *caught error*, not by the class.
    """
    tail = (
        f"a caught error answers #{instead}"
        if instead is not None
        else "POOP does not offer it"
    )
    raise MessageNotUnderstood(
        not_understood(cls.__name__, name, f"#{name} is Python's; {tail}"),
        name=name,
        obj=cls,
    )


def _refusal_for(name: str, instead: str | None) -> class_side:
    """A read-refusing class-side descriptor for one inherited name.

    Read-refusing rather than call-refusing because every name here is an
    *attribute*: `ValueError.args` carries no parentheses, so a refusal that
    waits for a call would hand back the descriptor instead. `add_note` and
    `with_traceback` are callables in CPython, but refusing them a step earlier
    is what a reader wants — the message is about the name, not the call.

    Installed on `PoopExcMeta`, which is where a `class_side` descriptor has to
    live: a class body's own descriptor is invoked as `__get__(None, owner)` and
    would answer itself, and `__dir__` filters the metaclass. `obj` and `value`
    ride along even though only two natives carry them, so the refusal asks the
    native before claiming a name is Python's — `AttributeError.obj` names why,
    and `ValueError.obj` keeps the plain "does not understand" that is the truth
    for it.
    """

    def refuse(cls: type) -> Never:
        native = getattr(cls, "_native", None)
        if native is None or not hasattr(native, name):
            raise MessageNotUnderstood(
                explain(cls, name, cls.__name__), name=name, obj=cls
            )
        return _refuse_python_attribute(cls, name, instead)

    return class_side_read_refusal(refuse, refuses=True)


def describe(exc: BaseException) -> str:
    """`<Kind>: <message>`, or the bare kind when the message is empty.

    `str(exc)` alone drops the class: a missing key would render as the bare
    `'zzz'`, with nothing to say a lookup failed, and a learner could not tell
    which class escaped a `Try`.

    The one composition of an exception's displayed form: the executor's
    uncaught report, a caught `Error`'s `__str__` and an exception instance a
    program built all show the same text. The kind is `poop_class_of`'s, so it
    is always one a program can write and always the one a handler is given.
    """
    name = poop_class_of(exc).__name__
    message = poop_message(exc)
    return f"{name}: {message}" if message else name


def with_notes(text: str, exc: BaseException) -> str:
    """`text`, `exc`'s sentence, with its notes under it, as a traceback shows them.

    A report's alone, as in CPython: `message()` and `print()` leave the notes
    out, as `str(e)` does. `__notes__` is read off the exception's own state,
    since a mirror answers no dunder to a lookup.
    """
    notes = vars(exc).get("__notes__", ())
    return "\n".join([text, *(note for note in notes if isinstance(note, str))])


def describe_uncaught(exc: BaseException) -> str:
    """`describe`, its notes and a group's members under it, as an uncaught report shows it.

    CPython's traceback draws a group as a tree of its members; each member
    here is one indented line, a nested group indented again under it, so the
    report names every error the group carried and not only their count.
    """
    lines = [with_notes(describe(exc), exc)]
    if isinstance(exc, BaseExceptionGroup):
        for member in _group_members_of(exc):
            lines.extend(f"  {line}" for line in describe_uncaught(member).splitlines())
    return "\n".join(lines)


def chain_links(exc: BaseException) -> list[tuple[bool, BaseException]]:
    """The links an uncaught report lists under `exc`, nearest first.

    Each is `(caused, link)`: `True` for an explicit cause, `False` for the
    exception that was being handled. CPython's rule for which link a
    traceback prints: the explicit cause when there is one, else the context
    unless it was suppressed — which every failure POOP composes is, by its
    `raise … from None`, so CPython's own exception never appears behind
    POOP's sentence. `Error.context` answers by the same rule. A handler can
    link two exceptions to each other, so the walk stops at one it has
    already seen.
    """
    links: list[tuple[bool, BaseException]] = []
    seen = {id(exc)}
    while True:
        if exc.__cause__ is not None:
            caused, link = True, exc.__cause__
        elif exc.__context__ is not None and not exc.__suppress_context__:
            caused, link = False, exc.__context__
        else:
            return links
        if id(link) in seen:
            return links
        seen.add(id(link))
        links.append((caused, link))
        exc = link


def describe_chain(exc: BaseException) -> list[str]:
    """`chain_links` worded: `caused by <Kind>: …` or `while handling <Kind>: …`."""
    return [
        f"{'caused by' if caused else 'while handling'} {describe(link)}"
        for caused, link in chain_links(exc)
    ]


# The instance side of the root mirror. An exception a program *built* —
# `ValueError("x")`, or an instance of its own `class Field(Exception)` — is a
# POOP object by descent, and answers what a *caught* `Error` answers:
# `message`, `kind`, and an instance-side `raise_()`, which is how a pre-built
# exception is raised. `with_traceback` is refused here too: it resolves through
# `BaseException`, and the refusals in `_PYTHON_ATTRIBUTES` sit on the
# metaclass, which instance lookup never consults
# (`doc/adr/0063-built-exceptions-have-a-poop-instance-side.md`).
#
# `__str__` is left to `Exception.__str__` on purpose: it is what
# `poop_message` reads, what CPython's own traceback prints, and what a
# program's `__str__` override replaces. `print` and `__repr__` compose the
# displayed form from it instead, through `describe`.


def _message(self: BaseException) -> Str:
    return Str(poop_message(self))


def _kind(self: BaseException) -> PoopExcMeta:
    return poop_class_of(self)


def _raise(self: BaseException) -> Never:
    raise self


def _cause_of(causes: tuple[object, ...]) -> BaseException | None:
    """The native cause `raise_from` was handed, or POOP's refusal.

    Resolved before anything is raised, so a wrong cause is reported instead
    of being raised past. A caught `Error` stands for the exception it wraps,
    a built instance for itself, and `None` (POOP's `none`) for Python's
    `None`, which is how `raise X from None` suppresses the context. An
    exception *class* is
    refused although CPython would instantiate it: a cause is something that
    happened, and a class has not.
    """
    if len(causes) == 1:
        (cause,) = causes
        if isinstance(cause, Error):
            return cause._exception
        if isinstance(cause, BaseException):
            return cause
        if cause is none:
            return None
        got = describe_operand(cause)
    else:
        got = "nothing" if not causes else _count(len(causes))
    raise MIRRORS["TypeError"](f"#raise_from takes an exception or none, got {got}")


def _raise_from(self: BaseException, *causes: object) -> Never:
    """`raise X from Y`, sent to `X`: signal this exception with a cause.

    A keyword on the class-side `raise_` is the alternative, and it would
    take a name away from the keywords that carry a program's own
    exception fields (`Field.raise_(code=7)`). Sent to the instance, it
    reads in Python's order.
    """
    raise self from _cause_of(causes)


def _argument(value: object) -> Object:
    """One of an exception's arguments, as a POOP value.

    An exception CPython raised answers no message, so it is handed over as the
    caught `Error` that stands for it, in a group's list of members too.
    """
    if isinstance(value, BaseException):
        if isinstance(type(value), PoopExcMeta):
            return cast("Object", value)
        return Error(value)
    if isinstance(value, list):
        return List(*map(_argument, value))
    return cast("Object", to_poop(value))


def arguments_of(exc: BaseException) -> Tuple:
    """`e.args`: what `exc` was built from, as Python's `args` answers it.

    CPython's own sentence, when it is the one argument, is answered in the
    words `message()` has for it, so the two agree as `args[0]` and `str(e)`
    do in Python.
    """
    # Off the descriptor: the mirror's own `args` is the property below.
    args: tuple[object, ...] = vars(BaseException)["args"].__get__(exc)
    if len(args) == 1 and isinstance(args[0], str) and args[0] == str(exc):
        return Tuple(Str(poop_message(exc)))
    return Tuple(*map(_argument, args))


def set_arguments(exc: BaseException, value: object) -> None:
    """`e.args = (…)`: any collection, kept as a tuple, as Python keeps it."""
    vars(BaseException)["args"].__set__(exc, tuple(a_collection(value, "args")))


def add_note(exc: BaseException, note: object) -> NoneClass:
    """`e.add_note("…")`: a line the reports print under the exception's sentence."""
    text = to_python(note)
    if not isinstance(text, str):
        raise MIRRORS["TypeError"](
            f"#add_note's note must be a str, got {describe_operand(note)}"
        )
    BaseException.add_note(exc, text)
    return none


def _is_identical(self: BaseException, other: object) -> Boolean:
    # A caught `Error` stands for the exception it wraps, this one included.
    held = other._exception if isinstance(other, Error) else other
    return to_boolean(self is held)


def _not_identical(self: BaseException, other: object) -> Boolean:
    return _is_identical(self, other).not_()


def _add_note(self: BaseException, note: object) -> NoneClass:
    return add_note(self, note)


def _print(
    self: BaseException,
    *,
    end: Str | NoneClass | None = None,
    flush: Boolean | NoneClass | None = None,
) -> NoneClass:
    # `Object.print` on the described form rather than on `str(self)`, which
    # is the bare message and has to stay so.
    builtins.print(  # noqa: T201
        describe(self),
        end=a_text(end, "print", "end", "\n"),
        flush=_unwrap_bool(flush, False),
    )
    return none


def _repr(self: BaseException) -> str:
    return describe(self)


def _is_refused_native(self: BaseException, name: str) -> bool:
    """Whether `name` is a `BaseException` attribute this instance refuses."""
    native = getattr(type(self), "_native", None)
    return refused_on_instance(name) and native is not None and hasattr(native, name)


def _getattribute(self: BaseException, name: str) -> object:
    if _is_refused_native(self, name):
        _refuse_python_attribute(type(self), name, _PYTHON_ATTRIBUTES[name])
    return Object.__getattribute__(self, name)


def _getattr(self: BaseException, name: str) -> object:
    # `Object.__getattr__`, re-asking first: the refusal above is an
    # `AttributeError`, so Python answers it by calling this hook, which would
    # otherwise replace the sentence with the generic near-miss one — the
    # detour `PoopMeta.__getattr__` documents. The dunder probe is refused on
    # the mirror rather than natively, since the table is built by the time an
    # instance exists.
    if _is_refused_native(self, name):
        _refuse_python_attribute(type(self), name, _PYTHON_ATTRIBUTES[name])
    if is_dunder(name):
        raise MIRRORS["AttributeError"](name)
    return cast("Object", self).does_not_understand(Str(name))


def _dir(self: BaseException) -> list[str]:
    # What `Object.dir` lists, minus the names the guard above refuses:
    # a listing must not advertise a name and then refuse it, on either side.
    return [
        name
        for name in object.__dir__(self)
        if not (is_message(name) and refused_on_instance(name))
    ]


_INSTANCE_SIDE: dict[str, object] = {
    "message": _message,
    "kind": _kind,
    "raise_": _raise,
    "raise_from": _raise_from,
    "add_note": _add_note,
    "is_identical": _is_identical,
    "not_identical": _not_identical,
    "print": _print,
    "__repr__": _repr,
    "__getattribute__": _getattribute,
    "__getattr__": _getattr,
    "__dir__": _dir,
}

# Under the message each answers: a wrong-arity call is reported from the
# function's name, and `cloak` below prefixes it with the class's.
for _key, _fn in _INSTANCE_SIDE.items():
    cloak_callable(cast("FunctionType", _fn), _key)


def _instance_side() -> dict[str, object]:
    """A copy of each instance-side function, for one root.

    `cloak` renames a class's own functions in place, so two roots sharing
    the functions would leave both named after whichever was cloaked last.
    """
    copies: dict[str, object] = {}
    for key, fn in _INSTANCE_SIDE.items():
        original = cast("FunctionType", fn)
        copy = FunctionType(
            original.__code__,
            original.__globals__,
            original.__name__,
            original.__defaults__,
            original.__closure__,
        )
        copy.__kwdefaults__ = original.__kwdefaults__
        copy.__qualname__ = original.__qualname__
        copy.__doc__ = original.__doc__
        copies[key] = copy
    return {**copies, "args": property(arguments_of, set_arguments)}


# A mirror whose native has two parents in CPython's tree: `ExceptionGroup`
# is a `BaseExceptionGroup` and an `Exception`, so `except_(Exception, …)`
# catches it and `ExceptionGroup.is_subclass(Exception)` answers `True`.
_SECOND_PARENTS: dict[type[BaseException], tuple[MirrorName, ...]] = {
    ExceptionGroup: ("Exception",)
}


def _make(
    native: type[BaseException],
    parent: MirrorName | type[Mirror] | None,
    namespace: dict[str, object] | None = None,
    second: tuple[MirrorName | type[Mirror], ...] = (),
) -> type[Mirror]:
    # A root also inherits Object, so a user's `class MyError(Exception)`
    # lands inside the Object tree and answers print()/class_name().
    if parent is None:
        bases: tuple[type, ...] = (native, Object)
    else:
        bases = (
            MIRRORS[parent] if isinstance(parent, str) else parent,
            *(
                MIRRORS[other] if isinstance(other, str) else other
                for other in _SECOND_PARENTS.get(native, second)
            ),
            native,
        )
    # Cast, not a wider annotation: a metaclass call answers `PoopExcMeta`, and
    # only the bases say the result is an exception class. Every branch above
    # puts a native exception in `bases`, so the claim holds.
    mirror = cast(
        "type[Mirror]",
        PoopExcMeta(
            native.__name__,
            bases,
            {
                "_native": native,
                "__module__": "builtins",
                "__slots__": (),
                # A no-op for every mirror but `KeyError`, whose `__str__`
                # answers `repr(args[0])` — so a POOP sentence handed to it
                # would come back wrapped in Python's quotes: `"dict has no key
                # 'b'"`. The missing key's own repr is the message's to
                # compose, not the exception class's to add.
                "__str__": Exception.__str__,
                **(_instance_side() if parent is None else {}),
                **(namespace or {}),
                # What a handler's `Error` forwards to the exception: the
                # names the module's exception answers beyond every exception.
                # A constructor the namespace carries is no such name.
                **(
                    {"_answers": frozenset(n for n in namespace if n[:1] != "_")}
                    if namespace
                    else {}
                ),
            },
        ),
    )
    # The mirrors are built by hand rather than through `Object.__init_subclass__`'s
    # `name=` keyword, so the cloak that names a class's own functions after it
    # is applied here; it only has anything to rename on the root.
    cloak(mirror, native.__name__)
    NATIVE_TO_POOP[native] = mirror
    return mirror


def _coded_attribute(
    native: type[BaseException], name: str, *, writable: bool = False
) -> property:
    """What a `Unicode*` error or a `SystemExit` carries, as a POOP value.

    Read through the native's own descriptor: the property shadows it on the
    mirror, and the codec machinery reads the C fields, not the attribute. An
    `OSError`'s fields are `writable`, as Python's are.
    """
    descriptor = vars(native)[name]

    def read(self: BaseException) -> object:
        from poop.types._bridge import to_poop  # noqa: PLC0415 — the bridge imports this module

        return to_poop(descriptor.__get__(self))

    read.__name__ = name
    if not writable:
        return property(read)

    def write(self: BaseException, value: object) -> None:
        descriptor.__set__(self, to_python(value))

    write.__name__ = name
    return property(read, write)


# What a `Unicode*` error is built from, in order: each argument's role and
# the natives CPython takes for it.
_CODED_ARGUMENTS: dict[
    type[UnicodeError], tuple[tuple[str, str, tuple[type, ...]], ...]
] = {
    UnicodeEncodeError: (
        ("encoding", "a str", (str,)),
        ("object", "a str", (str,)),
        ("start", "an int", (int,)),
        ("end", "an int", (int,)),
        ("reason", "a str", (str,)),
    ),
    UnicodeDecodeError: (
        ("encoding", "a str", (str,)),
        ("object", "a bytes", (bytes, bytearray)),
        ("start", "an int", (int,)),
        ("end", "an int", (int,)),
        ("reason", "a str", (str,)),
    ),
    UnicodeTranslateError: (
        ("object", "a str", (str,)),
        ("start", "an int", (int,)),
        ("end", "an int", (int,)),
        ("reason", "a str", (str,)),
    ),
}


def _coded_constructor(native: type[UnicodeError]) -> object:
    """A `Unicode*` error built from POOP values, as Python's is from natives.

    CPython parses the arguments as `str`s, a `bytes` and `int`s, so
    `UnicodeEncodeError("ascii", "é", 0, 1, "bad")` is handed the natives the
    POOP values hold, and an argument of the wrong kind is refused in POOP's
    words, naming its role (`doc/adr/0216-a-program-adds-and-reads-error-handlers.md`).
    A wrong count is left to CPython, which names no call.
    """
    roles = _CODED_ARGUMENTS[native]

    def init(self: BaseException, *args: object) -> None:
        natives = tuple(to_python(arg) for arg in args)
        for (role, kind, accepted), arg, value in zip(
            roles, args, natives, strict=False
        ):
            if not isinstance(value, accepted):
                raise MIRRORS["TypeError"](
                    f"#{native.__name__}'s {role} must be {kind}, "
                    f"got {article(type(arg).__name__)}"
                )
        native.__init__(self, *natives)

    return init


_OS_FIELDS = ("errno", "strerror", "filename", "filename2")
_ERRNO_AND_STRERROR = 2


def _os_error_constructor() -> object:
    """An `OSError` built from POOP values, as Python's is from natives.

    CPython parses the arguments as natives, and `OSError(2, "gone")` answers
    the subclass the number names, a `FileNotFoundError`, which it does only
    for `OSError` itself: the mirror asks the native which class it would be.
    """

    def new(cls: type[OSError], *args: object, **kwargs: object) -> object:
        if cls.__init__ is not MIRRORS["OSError"].__init__:
            # Python leaves the arguments to an `__init__` a subclass writes.
            return OSError.__new__(cls)
        natives = tuple(to_python(arg) for arg in args)
        kind: type = cls
        if cls is MIRRORS["OSError"] and len(natives) >= _ERRNO_AND_STRERROR:
            kind = NATIVE_TO_POOP.get(type(OSError(*natives[:2])), cls)
        return _parsed(cast("type[OSError]", kind), natives, kwargs)

    return new


def _parsed(
    kind: type[OSError], natives: tuple[object, ...], kwargs: dict[str, object]
) -> OSError:
    # CPython reads a third number as the count written only for its own
    # `BlockingIOError`, not for a subclass, which the mirror is.
    if (
        kind is MIRRORS["BlockingIOError"]
        and len(natives) == _ERRNO_AND_STRERROR + 1
        and isinstance(natives[2], int)
    ):
        made = OSError.__new__(kind, *natives[:2])
        vars(OSError)["characters_written"].__set__(made, natives[2])
        vars(BaseException)["args"].__set__(made, natives)
        return made
    # CPython's own parser fills the fields and the arguments from the
    # natives; its `__init__`, handed the POOP values next, leaves them be.
    return OSError.__new__(kind, *natives, **kwargs)


def _os_error_init(self: OSError, *args: object, **kwargs: object) -> None:
    """What `super().__init__(2, "gone")` fills, in a subclass that writes its own."""
    if type(self).__init__ is MIRRORS["OSError"].__init__:
        return
    made = _parsed(type(self), tuple(to_python(arg) for arg in args), kwargs)
    for field in _OS_FIELDS:
        setter = vars(OSError)[field]
        setter.__set__(self, setter.__get__(made))
    vars(BaseException)["args"].__set__(self, made.args)


def _os_error_str(self: OSError) -> str:
    """Python's `[Errno 2] gone: 'x'` for one built from its fields.

    One POOP raises carries its sentence alone and reads as that sentence,
    even with the fields copied onto it.
    """
    many = len(vars(BaseException)["args"].__get__(self)) > 1
    return OSError.__str__(self) if many else Exception.__str__(self)


_GROUP_ARGUMENTS = 2


def _group_members(name: str, members: object) -> list[BaseException]:
    """The natives a group is built from, as Python's is from a sequence.

    A caught `Error` stands for the exception it wraps, as it does as a
    cause; anything else that is no exception is refused in POOP's words,
    as CPython refuses it in its own.
    """
    natives = to_python(members)
    if not isinstance(natives, (list, tuple)):
        # A `deque`, or a program's own sequence.
        natives = positions(members)
    if natives is None:
        raise MIRRORS["TypeError"](
            f"#{name}'s exceptions must be a list or a tuple, "
            f"got {describe_operand(members)}"
        )
    found: list[BaseException] = []
    for member in map(to_python, natives):
        exception = member._exception if isinstance(member, Error) else member
        if not isinstance(exception, BaseException):
            raise MIRRORS["TypeError"](
                f"#{name} holds exceptions, got {describe_operand(member)}"
            )
        found.append(exception)
    if not found:
        raise MIRRORS["ValueError"](f"#{name} needs at least one exception")
    return found


def _group_arguments(
    cls: type, args: tuple[object, ...]
) -> tuple[str, list[BaseException]]:
    """A group's message and members, checked where the program wrote them."""
    name = cls.__name__
    if len(args) != _GROUP_ARGUMENTS:
        raise MIRRORS["TypeError"](
            f"{name} takes a message and a list of exceptions, got "
            f"{'nothing' if not args else _count(len(args))}"
        )
    message, members = args
    text = to_python(message)
    if not isinstance(text, str):
        raise MIRRORS["TypeError"](
            f"#{name}'s message must be a str, got {describe_operand(message)}"
        )
    natives = _group_members(name, members)
    if issubclass(cls, Exception):
        for member in natives:
            if not isinstance(member, Exception):
                raise MIRRORS["TypeError"](
                    f"an ExceptionGroup holds only exceptions under Exception, "
                    f"got {article(poop_class_of(member).__name__)} — build a "
                    f"BaseExceptionGroup for it"
                )
    return text, natives


def _group_new(cls: type[BaseExceptionGroup], *args: object) -> object:
    """A group built from POOP values: `ExceptionGroup("m", [ValueError("x")])`.

    `BaseExceptionGroup` answers an `ExceptionGroup` when every member is an
    `Exception`, as CPython's does for its own class only.
    """
    text, natives = _group_arguments(cls, args)
    kind: type[BaseExceptionGroup] = cls
    if cls is MIRRORS["BaseExceptionGroup"] and all(
        isinstance(member, Exception) for member in natives
    ):
        kind = cast("type[BaseExceptionGroup]", MIRRORS["ExceptionGroup"])
    return BaseExceptionGroup.__new__(kind, text, natives)


def _group_init(self: BaseExceptionGroup, *args: object) -> None:
    # The natives `__new__` was built from, so the arguments hold no POOP
    # value CPython would later read as a member.
    BaseExceptionGroup.__init__(self, *_group_arguments(type(self), args))


def _group_text(self: BaseExceptionGroup) -> str:
    message: str = vars(BaseExceptionGroup)["message"].__get__(self)
    return message


def _group_members_of(group: BaseExceptionGroup) -> tuple[BaseException, ...]:
    members: tuple[BaseException, ...] = vars(BaseExceptionGroup)["exceptions"].__get__(
        group
    )
    return members


def _group_exceptions(self: BaseExceptionGroup) -> object:
    """The members of a built group, as it was built from them.

    One POOP built is itself, so CPython's `traceback`, which `Logging`
    formats an error with and which reads each member's traceback, still
    walks the group. One CPython raised, handed in as a caught `Error`,
    answers as that `Error` again, since the native answers no message.
    """
    return Tuple(*map(_shown_member, _group_members_of(self)))


def _caught_group_exceptions(self: BaseExceptionGroup) -> object:
    """The members of a caught group, each a caught `Error`, as a handler is handed one."""
    return Tuple(*(Error(member) for member in _group_members_of(self)))


def _group_condition(
    selector: str, condition: object
) -> Callable[[BaseException], bool]:
    """What `split` and `subgroup` match on, as a predicate on each member.

    A predicate even for a class: CPython matches a class by subtype, which a
    mirror is not of the native it stands for, so `split(LookupError)` would
    miss the `KeyError` a `Dict` raised. `isinstance` asks the mirror, as
    `except_` does. A block is handed each member as an `Error`.
    """
    from poop.types.try_ import _exception_kind  # noqa: PLC0415 — try_ imports error, which imports this module

    if callable(condition) and not isinstance(condition, type):
        return lambda member: bool(condition(Error(member)))
    members = condition._items if isinstance(condition, Tuple) else (condition,)
    if not all(isinstance(member, type) for member in members):
        raise MIRRORS["TypeError"](
            f"#{selector} takes an exception class, a tuple of them or a block, "
            f"got {describe_operand(condition)}"
        )
    kind = _exception_kind(condition)
    return lambda member: isinstance(member, kind)


def _built(group: BaseExceptionGroup | None) -> Object:
    """A part of a group a program built: a group too, or a native's `Error`."""
    if group is None:
        return none
    own = isinstance(type(group), PoopExcMeta)
    return cast("Object", group) if own else Error(group)


def _caught(group: BaseExceptionGroup | None) -> Object:
    return none if group is None else Error(group)


def group_parts(
    group: BaseExceptionGroup,
    matches: Callable[[BaseException], bool],
    *,
    with_rest: bool = True,
) -> tuple[Any, Any]:
    """Python's `split`, which hands a program's `derive` a POOP `list`.

    `subgroup` has no use for the rest, and derives no group of it.
    """
    if not _derives(group):
        return BaseExceptionGroup.split(group, matches)
    if matches(group):
        return group, None
    matching: list[BaseException] = []
    others: list[BaseException] = []
    for member in _group_members_of(group):
        if isinstance(member, BaseExceptionGroup):
            match, rest = group_parts(member, matches, with_rest=with_rest)
        else:
            match, rest = (member, None) if matches(member) else (None, member)
        if match is not None:
            matching.append(match)
        if rest is not None and with_rest:
            others.append(rest)
    return _derived(group, matching), _derived(group, others)


def _derives(group: BaseExceptionGroup) -> bool:
    """Whether `group`, or one it holds, is of a class that writes `derive`."""
    return written_by_program(group, "derive") or any(
        _derives(member)
        for member in _group_members_of(group)
        if isinstance(member, BaseExceptionGroup)
    )


def _derived(
    group: BaseExceptionGroup, members: list[BaseException]
) -> BaseExceptionGroup | None:
    """A part of `group`, with what CPython copies onto it."""
    if not members:
        return None
    made = to_python(cast("Any", group).derive(List(*map(_shown_member, members))))
    if not isinstance(made, BaseExceptionGroup):
        raise MIRRORS["TypeError"](
            f"derive must answer an ExceptionGroup, got {describe_operand(made)}"
        )
    made.__traceback__ = group.__traceback__
    made.__context__ = group.__context__
    made.__cause__ = group.__cause__
    made.__suppress_context__ = group.__suppress_context__
    if notes := getattr(group, "__notes__", None):
        made.__notes__ = list(notes)
    return made


def _shown_member(member: BaseException) -> Object:
    own = isinstance(type(member), PoopExcMeta)
    return cast("Object", member) if own else Error(member)


def _group_splitter(
    part: Callable[[BaseExceptionGroup | None], Object],
) -> Callable[[BaseExceptionGroup, object], object]:
    def split(self: BaseExceptionGroup, condition: object) -> object:
        """Python's `split`: the matching part and the rest, `none` for an empty one."""
        matches = _group_condition("split", condition)
        match, rest = group_parts(self, matches)
        return Tuple(part(match), part(rest))

    return split


def _bound(message: Callable[..., object]) -> Callable[[BaseExceptionGroup], object]:
    """A message as a caught `Error` reads it: sent to the group it holds."""
    return lambda group: MethodType(message, group)


def _group_picker(
    part: Callable[[BaseExceptionGroup | None], Object],
) -> Callable[[BaseExceptionGroup, object], object]:
    def subgroup(self: BaseExceptionGroup, condition: object) -> object:
        """Python's `subgroup`: the matching part, or `none`."""
        matches = _group_condition("subgroup", condition)
        return part(group_parts(self, matches, with_rest=False)[0])

    return subgroup


def _group_derive(self: BaseExceptionGroup, members: object) -> object:
    """A group of `members` with this one's message, as `split` builds its parts.

    Python's `derive` builds a `BaseExceptionGroup`; this builds its mirror, so
    the parts `split` answers are POOP's too.
    """
    group: type = MIRRORS["BaseExceptionGroup"]
    return group(Str(_group_text(self)), members)


# What each builtin's instance answers beyond every exception, as Python's does.
_CODED = ("encoding", "object", "start", "end", "reason")
_NAMESPACES: dict[str, dict[str, object]] = {
    **{
        native.__name__: {
            "__init__": _coded_constructor(native),
            # Python's sentence, which reads the fields, not `Exception`'s, which
            # would print the five arguments as a tuple.
            "__str__": native.__str__,
            **{name: _coded_attribute(native, name, writable=True) for name in _CODED},
        }
        for native in (UnicodeEncodeError, UnicodeDecodeError, UnicodeTranslateError)
    },
    "SystemExit": {"code": _coded_attribute(SystemExit, "code", writable=True)},
    # What a generator's `return` answers, carried by the `StopIteration` that
    # ends it (ADR 264).
    "StopIteration": {"value": _coded_attribute(StopIteration, "value", writable=True)},
    "OSError": {
        "__new__": _os_error_constructor(),
        "__init__": _os_error_init,
        "__str__": _os_error_str,
        **{name: _coded_attribute(OSError, name, writable=True) for name in _OS_FIELDS},
    },
    # What `Pickle.loads` sets on the error it raises for a missing module:
    # the module's `name`, and `msg`, `path` and `name_from` as Python has them.
    "ImportError": {
        name: _coded_attribute(ImportError, name, writable=True)
        for name in ("msg", "name", "path", "name_from")
    },
    "NameError": {"name": _coded_attribute(NameError, "name", writable=True)},
    "AttributeError": {"name": _coded_attribute(AttributeError, "name", writable=True)},
    # A group's members and Python's three messages on them (ADR 266).
    "BaseExceptionGroup": {
        "__new__": _group_new,
        "__init__": _group_init,
        "__str__": BaseExceptionGroup.__str__,
        "exceptions": property(_group_exceptions),
        "_caught_exceptions": _caught_group_exceptions,
        "split": _group_splitter(_built),
        "_caught_split": _bound(_group_splitter(_caught)),
        "subgroup": _group_picker(_built),
        "_caught_subgroup": _bound(_group_picker(_caught)),
        "derive": _group_derive,
    },
    "BlockingIOError": {
        "characters_written": _coded_attribute(
            OSError, "characters_written", writable=True
        )
    },
}


def _build(native: type[BaseException], parent: MirrorName | None) -> None:
    namespace = _NAMESPACES.get(native.__name__)
    if issubclass(native, OSError) and native is not OSError:
        # Each mirror is handed `Exception.__str__`, so the family's is handed
        # down by hand.
        namespace = {"__str__": _os_error_str, **(namespace or {})}
    if native is ExceptionGroup:
        # Handed down by hand for the same reason as the `OSError` family's.
        namespace = {"__str__": cast("object", BaseExceptionGroup.__str__)}
    MIRRORS[cast("MirrorName", native.__name__)] = _make(native, parent, namespace)


def module_mirror(
    native: type[BaseException],
    parent: MirrorName | type[Mirror],
    namespace: dict[str, object] | None = None,
    *,
    also: MirrorName | tuple[MirrorName | type[Mirror], ...] = (),
) -> type[Mirror]:
    """A mirror of an exception a mirrored module defines, such as `re.PatternError`.

    `parent` names a builtin mirror, or is another module mirror, as
    `decimal`'s signals descend from one another.

    Built as the builtin mirrors are, and known to `poop_class_of`, so a
    caught one answers its own `kind()`. Kept out of `MIRRORS`, which
    `ExceptionTransformer` binds into every program: a program reaches it
    through the class that mirrors its module (`Re.PatternError`), as a
    Python program reaches it through the module.

    `namespace` adds what the module's exception answers beyond every
    exception, as `urllib.error.HTTPError` is also a response. `also` names
    the second parent of one that has two, as `calendar.IllegalMonthError`
    is an `IndexError` too, or is a tuple of the others of one with more.
    """
    if issubclass(native, OSError) and native.__str__ is OSError.__str__:
        # Handed down by hand, as the builtins of the family have it.
        namespace = {"__str__": _os_error_str, **(namespace or {})}
    if issubclass(native, OSError) and native.__init__ is not OSError.__init__:
        # Its own stands before the one the mirror of `OSError` hands down.
        namespace = {"__init__": native.__init__, **(namespace or {})}
    return _make(native, parent, namespace, (also,) if isinstance(also, str) else also)


def _install_refusals() -> None:
    for name, instead in _PYTHON_ATTRIBUTES.items():
        refusal = _refusal_for(name, instead)
        # `__set_name__` is only called for descriptors written in a class body,
        # and these are installed after `PoopExcMeta` is built — so it is called
        # here: it names the function through `cloak_callable` and fills
        # `_name`, which `__set__` reads when it refuses a rebind.
        refusal.__set_name__(PoopExcMeta, name)
        setattr(PoopExcMeta, name, refusal)


def _build_mirrors() -> None:
    for native, parent in _HIERARCHY:
        _build(native, parent)


_install_refusals()
_build_mirrors()


# The module of `poop/types` whose import mirrors the exceptions a standard
# library module defines, by the name those exceptions carry in `__module__`.
# A mirrored module is loaded by the program that names it
# (`doc/adr/0325-a-mirrored-module-is-loaded-by-the-program-that-names-it.md`),
# and an exception crosses modules: `Zipfile` raises `zlib.error` in a program
# that never names `Zlib`. `tests/test_startup.py` holds the table complete.
_MIRRORED_IN: dict[str, str] = {
    "_csv": "csv_dialect",
    "_lzma": "lzma_",
    "_pickle": "pickle_",
    "_queue": "queue_",
    "argparse": "argparse_",
    "asyncio.exceptions": "async_",
    "asyncio.queues": "async_",
    "binascii": "binascii_",
    "calendar": "calendar_",
    "compression.zstd": "zstd_",
    "concurrent.futures._base": "concurrent_futures",
    "concurrent.futures.process": "concurrent_futures",
    "concurrent.futures.thread": "concurrent_futures",
    "configparser": "configparser_",
    "copy": "copy_",
    "dataclasses": "dataclasses_",
    "dbm": "dbm_",
    "decimal": "decimal_signals",
    "email.errors": "email_",
    "ftplib": "ftplib_",
    "getpass": "getpass_",
    "graphlib": "graphlib_",
    "gzip": "gzip_",
    "http.client": "http_errors",
    "http.cookiejar": "http_cookiejar",
    "http.cookies": "http_errors",
    "imaplib": "imaplib_",
    "io": "io_",
    "ipaddress": "ipaddress_",
    "json.decoder": "json_",
    "locale": "locale_",
    "mailbox": "mailbox_",
    "multiprocessing.context": "multiprocessing_",
    "netrc": "netrc_",
    "pathlib": "path_",
    "plistlib": "plistlib_",
    "poplib": "poplib_",
    "queue": "queue_",
    "re": "re_",
    "shelve": "shelve_",
    "shutil": "shutil_",
    "signal": "signal_",
    "smtplib": "smtplib_",
    "socket": "socket_",
    "sqlite3": "sqlite3_",
    "ssl": "ssl_",
    "statistics": "statistics_",
    "struct": "struct_",
    "subprocess": "subprocess_",
    "tarfile": "tarfile_",
    "termios": "termios_",
    "threading": "threading_",
    "tomllib": "tomllib_",
    "unittest.case": "unittest_",
    "unittest.mock": "unittest_mock",
    "urllib.error": "urllib_request",
    "wave": "wave_",
    "webbrowser": "webbrowser_",
    "xml.etree.ElementTree": "elementtree_",
    "xmlrpc.client": "xmlrpc_client",
    "zipfile": "zipfile_",
    "zlib": "zlib_",
    "zoneinfo._common": "zoneinfo_",
    "zoneinfo._tzpath": "zoneinfo_",
}


def mirror_of(native: type) -> type[Mirror] | None:
    """The mirror of `native`, once the module that builds it is loaded."""
    found = NATIVE_TO_POOP.get(native)
    if found is None and (module := _MIRRORED_IN.get(native.__module__)) is not None:
        import_module(f"poop.types.{module}")
        found = NATIVE_TO_POOP.get(native)
    return found


def poop_class_of(exc: BaseException) -> PoopExcMeta:
    """The POOP class answering for `exc` — its mirror, or the nearest one.

    A user's own exception is already a POOP class and answers for itself. An
    unmirrored native (`GeneratorExit`, say) answers with the closest mirrored
    ancestor rather than leaking the raw class back out, and `BaseException`,
    every native's ancestor, is mirrored, so there always is one.
    """
    found = (
        base if isinstance(base, PoopExcMeta) else mirror_of(base)
        for base in type(exc).__mro__
    )
    return next(mirror for mirror in found if mirror is not None)
