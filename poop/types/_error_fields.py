"""Exceptions Python builds from their parts, such as `CalledProcessError(3, cmd)`.

Python's `__init__` sets a field for each part and words the sentence from
them. The mirror is built the same way: a native one is made from the
arguments, and the mirror keeps its fields, natives still, and its `args`. Each
field is read as a POOP value, and the sentence is Python's own `__str__`
(`doc/adr/0318-an-exception-python-builds-from-its-parts-is-built-from-them.md`).
"""

from typing import TYPE_CHECKING, Any, cast

from poop.types import mirrors
from poop.types._live import lent, live
from poop.types._raised import reraise_programs_own

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.exceptions import Mirror

# Where a mirror keeps the native fields: under a name of its own, since one
# of them may be `message`, which is a message every POOP exception answers.
_FIELDS = "_fields"


# Where a native one that stands for an exception of POOP's keeps it.
RAISED = "_raised"


def _fields(exc: BaseException) -> dict[str, object]:
    """`exc`'s native fields, `exc` a mirror or an exception Python raised."""
    return vars(exc).get(_FIELDS, vars(exc))


def fields_of(value: object) -> dict[str, object]:
    """The fields of an exception of a module's, and none of any other object."""
    return getattr(value, "__dict__", {}).get(_FIELDS, {})


def _natives(exc: BaseException) -> tuple[object, ...]:
    """`exc`'s arguments as it keeps them: a mirror answers `args` as POOP values."""
    args: tuple[object, ...] = vars(BaseException)["args"].__get__(exc)
    return args


def field(name: str, stored: str | None = None) -> Any:  # noqa: ANN401 — a property, for `module_mirror`'s namespace
    """A field of the module's exception, read and assigned as a POOP value.

    `stored` is the name Python keeps it under, where its own is a property.
    """
    key = stored or name

    def read(self: BaseException) -> object:
        return live(_fields(self).get(key))

    def write(self: BaseException, value: object) -> None:
        _fields(self)[key] = lent(value)

    read.__name__ = write.__name__ = name
    return property(read, write)


def filled(mirror: BaseException, native: BaseException) -> None:
    """Give `mirror` what `native` carries: its arguments and its fields.

    `native` may be a mirror already, where one wrapper's call is made under
    another's, as `ConfigParser.getfloat` makes `get`'s.
    """
    mirror.args = _natives(native)
    vars(mirror)[_FIELDS] = dict(_fields(native))


def copied(mirror: type[Mirror], exc: BaseException) -> BaseException:
    """`exc`, which Python raised, as an instance of `mirror`.

    Copied, not rebuilt: some classes word their arguments in `__init__`, and a
    second pass would word them twice.
    """
    copy = cast("Any", mirror).__new__(mirror, *_natives(exc))
    filled(copy, exc)
    return copy


def python_s[E: BaseException](native: type[E], exc: BaseException) -> E:
    """`exc`, a mirror, as the native exception Python's own code reads."""
    args = _natives(exc)
    twin = native.__new__(native, *args)
    twin.args = args
    vars(twin).update(_fields(exc))
    return twin


def built(
    native: type[BaseException],
    *fields: str,
    build: Callable[..., BaseException] | None = None,
    **more: object,
) -> dict[str, object]:
    """The namespace, for `module_mirror`, of an exception built from its parts.

    `build` makes the native one, of the POOP arguments, where checking them
    or crossing them takes more than `to_python`. `more` is what else the mirror
    answers.
    """

    def from_natives(*args: object, **kwargs: object) -> BaseException:
        natives = {key: lent(value) for key, value in kwargs.items()}
        return native(*map(lent, args), **natives)

    make = build or from_natives

    def init(self: BaseException, *args: object, **kwargs: object) -> None:
        try:
            twin = make(*args, **kwargs)
        except (TypeError, ValueError, AttributeError) as exc:
            reraise_programs_own(exc)
            raise mirrors.TypeError(str(exc)) from None
        filled(self, twin)

    def text(self: BaseException) -> str:
        # Worded by a native one, whose `__str__` compares and formats natives.
        if _FIELDS not in vars(self):
            # A program's subclass whose `__init__` never sent `super()` its own.
            return Exception.__str__(self)
        return native.__str__(python_s(native, self))

    return {
        "__init__": init,
        "__str__": text,
        **{name: field(name) for name in fields},
        **more,
    }
