"""`Copy`, the injected class that mirrors Python's `copy` module.

Built as `Math` is
(`doc/adr/0147-copy-is-an-injected-class-mirroring-the-copy-module.md`): its
functions are messages of the class, under `copy`'s names and with `copy`'s
parameters, and `copy.Error` is its attribute.
"""

import copy
import re
from functools import partial
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._copying import native_memo
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.dict import Dict
from poop.types.exceptions import module_mirror
from poop.types.named_tuple import _NamedTuple
from poop.types.object import Object

if TYPE_CHECKING:
    from collections.abc import Callable


Error = module_mirror(copy.Error, "Exception")

# What CPython and POOP say about a value `copy` cannot rebuild.
_UNCOPYABLE = (
    "cannot pickle",
    "does not support",
    "has no constructor",
    "has no instances",
)
_UNEXPECTED = re.compile(r"unexpected keyword argument ('\w+')")


def _answer[R](
    fn: Callable[..., R], selector: str, x: object, /, **changes: object
) -> R:
    """`fn`'s answer, with a refusal worded as POOP's.

    CPython refuses a value it cannot copy as `cannot pickle '_io.TextIOWrapper'
    object` or `replace() does not support int objects`: the first names a
    protocol and a native class no program can spell, the second a call. A
    POOP value a module answers (a `File`, a `Pattern`) has no constructor for
    `copy` to call, and refuses in a sentence about constructing one. Each
    becomes the one sentence, naming the message and the receiver's class; a
    field `replace` does not know is named as the field.
    """
    try:
        return fn(x, **changes)
    except copy.Error as exc:
        reraise_programs_own(exc)
        raise Error(str(exc)) from None
    except (TypeError, mirrors.TypeError) as exc:
        reraise_programs_own(exc)
        text = str(exc)
        unexpected = _UNEXPECTED.search(text)
        if unexpected:
            raise mirrors.TypeError(
                f"#{selector} has no field {unexpected[1]} to change "
                f"on {article(type(x).__name__)}"
            ) from None
        if any(marker in text for marker in _UNCOPYABLE):
            raise mirrors.TypeError(
                f"#{selector} cannot copy {article(type(x).__name__)}"
            ) from None
        raise
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


def _replace_named(obj: _NamedTuple, /, **changes: Object) -> object:
    return obj.replace(**changes)


@final
class Copy(Object, name="Copy"):
    """Python's `copy`, as a class: `Copy.copy(xs)`, `Copy.deepcopy(tree)`.

    Every name in Python 3.15's `copy.__all__`. `tests/test_types/test_copy.py`
    holds the class to it, so a name a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    Error = Error

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Copy has no instances — send its functions to the class, "
            "as in Copy.deepcopy(xs)"
        )

    @staticmethod
    def copy(x: object, /) -> object:
        return _answer(copy.copy, "copy", x)

    @staticmethod
    def deepcopy(x: object, memo: object = None, /) -> object:
        """`memo` is what a `__deepcopy__` was handed, passed on to its parts."""
        if _is_absent(memo):
            return _answer(copy.deepcopy, "deepcopy", x)
        if not isinstance(memo, Dict):
            raise mirrors.TypeError(
                f"#deepcopy's memo must be a dict, got {article(type(memo).__name__)}"
            )
        native = native_memo(memo)
        copied = _answer(partial(copy.deepcopy, memo=native), "deepcopy", x)
        for key, value in native.items():
            memo._data[to_poop(key)] = to_poop(value)
        return copied

    @staticmethod
    def replace(obj: object, /, **changes: object) -> object:
        if isinstance(obj, _NamedTuple):
            # Python's named tuples answer `__replace__` with `_replace`, which
            # POOP's answer as `replace`.
            return _answer(_replace_named, "replace", obj, **changes)
        if not hasattr(type(obj), "__replace__"):
            # A POOP value whose Python twin answers `__replace__` (a `Date`,
            # a `TimeDelta`) is replaced as that twin is, and answered back as
            # POOP's.
            native = to_python(obj)
            if native is not obj and hasattr(type(native), "__replace__"):
                fields = {name: to_python(value) for name, value in changes.items()}
                return to_poop(_answer(copy.replace, "replace", native, **fields))
        return _answer(copy.replace, "replace", obj, **changes)
