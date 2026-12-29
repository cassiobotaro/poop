"""The rest of Python's `os`, sent through one bridge (ADR 248).

ADRs 195 and 223 wrote `Os`'s first calls by hand, each refusing a wrong kind
in its own words. The other three hundred names are Python's own functions,
constants and result classes, and they behave as Python's: a POOP argument is
handed to the native as the value it wraps, the native's answer comes back
as the POOP value for it, an `OSError` is raised as its mirror, and a kind the
native refuses is refused in POOP's words, naming the message and what it was
sent.

The answers that are not plain values have wrappers here: the struct
sequences (`stat_result`, `uname_result`, `terminal_size` …) are tuples whose
fields read as Python's do, a `DirEntry` answers Python's messages, and
`scandir`, `walk` and `fwalk` are iterators. `walk`'s directory list is the
program's to prune, as in Python: what it leaves in the list is what the walk
goes on into.
"""

import os
import re
from types import MemberDescriptorType
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._iterator_base import _IteratorBase
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._raw import BUFFERS, _faithful
from poop.types._taken import entered
from poop.types.block import Block
from poop.types.boolean import Boolean, to_boolean
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath, _mirrored
from poop.types.path_ import answer as on_disk
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

# CPython's own arity sentence, `chmod() missing required argument 'mode'`:
# the one shape left to CPython, with the callee named as POOP's.
_ARITY = re.compile(r"^(\w+)\(\) ((?:takes|missing|got) .*)$")


def native(value: object) -> object:
    """The value a POOP argument stands for, as Python's `os` takes it."""
    value = pathed(value)
    if isinstance(value, (PurePath, StructResult, DirEntry)):
        return value._native
    if isinstance(value, Block):
        return _callback(value)
    if isinstance(raw := _faithful(value), BUFFERS):
        # Itself and no copy, so `readv` fills the program's own.
        return raw
    if isinstance(value, List):
        return [native(item) for item in value]
    if type(value) is Tuple:
        return tuple(map(native, value))
    converted = to_python(value)
    # `Os.environ` and the like: what `posix_spawn` takes as an environment.
    entries = entered(value) if converted is value else None
    return converted if entries is None else entries


def _callback(block: Block[..., object]) -> Callable[..., object]:
    """`block`, called by Python with POOP arguments and answering a native."""

    def call(*args: object) -> object:
        return to_python(block(*(_handed(arg) for arg in args)))

    return call


def _handed(value: object) -> object:
    """What a native hands a program's block: an error as its mirror."""
    if isinstance(value, OSError):
        return _mirrored(value)
    return answered(value)


def answered(value: object) -> Any:  # noqa: ANN401 — one case per kind of answer; a POOP value of any class
    """The POOP value for what a native `os` call answers."""
    if value is None:
        return none
    struct = _STRUCTS.get(type(value))
    if struct is not None:
        return struct._of(value)
    if type(value).__name__ == "ScandirIterator":
        return Scandir._of(value)
    if isinstance(value, list):
        return List(*(answered(v) for v in value))
    if isinstance(value, tuple):
        return Tuple(*(answered(v) for v in value))
    return to_poop(value)


def sent(
    name: str, fn: Callable[..., object], /, *args: object, **kwargs: object
) -> Any:  # noqa: ANN401 — a POOP value of any class
    """`fn` called with `args` as natives, its answer as POOP's."""
    return answered(called(name, fn, *args, **kwargs))


def called(
    name: str, fn: Callable[..., Any], /, *args: object, **kwargs: object
) -> Any:  # noqa: ANN401 — the native's answer
    """`fn`'s native answer for `args` sent as natives.

    A kind the native refuses is refused in POOP's words: CPython's own
    wording (`'str' object cannot be interpreted as an integer`) names its
    types, not the program's.
    """
    natives = [native(arg) for arg in args]
    keywords = {key: native(value) for key, value in kwargs.items()}
    try:
        return on_disk(fn, *natives, **keywords)
    except TypeError as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(reworded(name, exc, args, kwargs)) from None


def reworded(
    name: str,
    exc: TypeError,
    args: tuple[object, ...],
    kwargs: dict[str, object],
    owner: str = "Os",
) -> str:
    """CPython's refusal of a kind, as POOP's: the message and what it was sent."""
    arity = _ARITY.match(str(exc))
    if arity is not None:
        return f"{owner}.{name}() {arity[2]}"
    sent_kinds = [article(type(a).__name__) for a in args]
    sent_kinds += [f"{article(type(v).__name__)} as {k}" for k, v in kwargs.items()]
    if not sent_kinds:
        return f"#{name} cannot be sent without arguments"
    listed = (
        sent_kinds[0]
        if len(sent_kinds) == 1
        else f"{', '.join(sent_kinds[:-1])} and {sent_kinds[-1]}"
    )
    return f"#{name} cannot take {listed}"


def bridged(name: str) -> staticmethod[..., object]:
    """`Os.<name>`, Python's `os.<name>` through the bridge."""
    fn = getattr(os, name)

    def send(*args: object, **kwargs: object) -> object:
        return sent(name, fn, *args, **kwargs)

    send.__name__ = name
    send.__qualname__ = f"Os.{name}"
    send.__doc__ = f"Python's `os.{name}`, as Python's answers it."
    return staticmethod(send)


# --- the struct sequences ----------------------------------------------------


def replaced[S](value: S, changes: dict[str, object]) -> S:
    """What `Copy.replace` answers for `value`, a struct sequence of Python's."""
    kind = type(value).__name__
    fields = {
        name
        for name, member in vars(type(value)).items()
        if isinstance(member, MemberDescriptorType)
    }
    if unknown := changes.keys() - fields:
        raise mirrors.TypeError(
            f"#replace has no field {min(unknown)!r} to change on {article(kind)}"
        )
    natives = {name: native(change) for name, change in changes.items()}
    try:
        return cast("Any", value).__replace__(**natives)
    except TypeError as exc:
        # One with a field Python gives no name, as `stat_result` has.
        reraise_programs_own(exc)
        raise mirrors.TypeError(f"#replace cannot copy {article(kind)}") from None


class StructResult(Tuple, name="struct_result"):
    """A struct sequence of `os`'s: a tuple whose fields read by name.

    `Os.stat("a.txt").st_size`, `Os.uname().sysname`, `Os.get_terminal_size().columns`.
    Built from a sequence, as Python's are: `Os.sched_param(0)`.
    """

    __slots__ = ("_native",)

    _native: Any
    _NATIVE: ClassVar[type]

    def __init__(self, *args: object, **kwargs: object) -> None:
        made = called(type(self).__name__, self._NATIVE, *args, **kwargs)
        self._native = made
        Tuple.__init__(self, *(answered(field) for field in made))

    @classmethod
    def _of(cls, value: object) -> Self:
        made = object.__new__(cls)
        made._native = value
        Tuple.__init__(made, *(answered(field) for field in value))  # ty: ignore[not-iterable]
        return made

    def __replace__(self, /, **changes: object) -> Self:
        return self._of(replaced(self._native, changes))

    def __str__(self) -> str:
        return repr(self._native)

    def __repr__(self) -> str:
        return str(self)


def _field(name: str) -> property:
    def read(self: StructResult) -> object:
        return answered(getattr(self._native, name))

    read.__name__ = name
    return property(read)


def struct_type(native_type: type, module: str = "os") -> type[StructResult]:
    """The POOP class of a struct sequence of `module`'s, as `os.stat_result`."""
    name = native_type.__name__
    namespace: dict[str, object] = {
        "__slots__": (),
        "__module__": __name__,
        "__doc__": f"Python's `{module}.{name}`: a tuple whose fields read by name.",
        "_NATIVE": native_type,
    }
    for field, member in vars(native_type).items():
        if type(member).__name__ == "member_descriptor":
            namespace[field] = _field(field)
    for count in ("n_fields", "n_sequence_fields", "n_unnamed_fields"):
        namespace[count] = Int(getattr(native_type, count))
    made: Any = type(StructResult)(name, (StructResult,), namespace, name=name)
    return made


STRUCT_NAMES = (
    "stat_result",
    "statvfs_result",
    "terminal_size",
    "times_result",
    "uname_result",
    "waitid_result",
    "sched_param",
)
STRUCTS: dict[str, type[StructResult]] = {
    name: struct_type(getattr(os, name)) for name in STRUCT_NAMES if hasattr(os, name)
}
_STRUCTS = {cls._NATIVE: cls for cls in STRUCTS.values()}


# --- scandir's entries and iterators -----------------------------------------


def _flag(value: object) -> bool:
    if isinstance(value, (bool, Boolean, int, Int)):
        return bool(to_python(value))
    raise mirrors.TypeError(
        f"#follow_symlinks must be a bool, got {article(type(value).__name__)}"
    )


@final
class DirEntry(Object, name="DirEntry"):
    """One entry `Os.scandir` answers: its `name`, its `path`, and what it is."""

    __slots__ = ("_native",)

    _native: os.DirEntry[Any]

    def __new__(cls, *_args: object, **_kwargs: object) -> Self:
        raise mirrors.TypeError("DirEntry has no constructor — Os.scandir answers them")

    @classmethod
    def _of(cls, value: os.DirEntry[Any]) -> DirEntry:
        made = object.__new__(cls)
        made._native = value
        return made

    def __fspath__(self) -> Any:  # noqa: ANN401 — a `str` or a `bytes`, as it was scanned
        return self._native.path

    @property
    def name(self) -> object:
        return answered(self._native.name)

    @property
    def path(self) -> object:
        return answered(self._native.path)

    def inode(self) -> Int:
        return Int(on_disk(self._native.inode))

    def is_dir(self, *, follow_symlinks: object = True) -> Boolean:
        return to_boolean(
            on_disk(self._native.is_dir, follow_symlinks=_flag(follow_symlinks))
        )

    def is_file(self, *, follow_symlinks: object = True) -> Boolean:
        return to_boolean(
            on_disk(self._native.is_file, follow_symlinks=_flag(follow_symlinks))
        )

    def is_symlink(self) -> Boolean:
        return to_boolean(on_disk(self._native.is_symlink))

    def is_junction(self) -> Boolean:
        return to_boolean(on_disk(self._native.is_junction))

    def stat(self, *, follow_symlinks: object = True) -> object:
        return answered(
            on_disk(self._native.stat, follow_symlinks=_flag(follow_symlinks))
        )

    def __str__(self) -> str:
        return f"<DirEntry {self._native.name!r}>"

    def __repr__(self) -> str:
        return str(self)


@final
class Scandir(_IteratorBase[DirEntry], name="scandir"):
    """`Os.scandir`'s entries, one at a time; closed by `close` or `With`."""

    __slots__ = ("_native",)

    _native: Any

    @classmethod
    def _of(cls, value: Any) -> Scandir:  # noqa: ANN401 — CPython's `ScandirIterator`
        made = cls(map(DirEntry._of, value))
        made._native = value
        return made

    def close(self) -> Object:
        self._native.close()
        return none

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self._native.close()


@final
class Walk(_IteratorBase[Tuple], name="walk"):
    """`Os.walk`'s and `Os.fwalk`'s directories, one tuple each."""

    __slots__ = ()


def walked(name: str, *args: object, **kwargs: object) -> Walk:
    """`os.walk` or `os.fwalk`, its directory list the program's to prune.

    Python's walk goes on into what is left in the list it yielded, so the
    program's list is copied back into the native's before the walk resumes.
    """
    steps: Iterator[tuple[Any, ...]] = called(name, getattr(os, name), *args, **kwargs)

    def walk() -> Iterator[Tuple]:
        try:
            for step in steps:
                dirs = List(*(answered(d) for d in step[1]))
                yield Tuple(
                    answered(step[0]), dirs, *(answered(rest) for rest in step[2:])
                )
                step[1][:] = [to_python(d) for d in dirs._items]
        except TypeError as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(reworded(name, exc, args, kwargs)) from None

    return Walk(walk())
