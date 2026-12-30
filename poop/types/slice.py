from typing import TYPE_CHECKING, override

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._ordered import _OrderedMixin
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.none import NoneClass, none
from poop.types.object import Object

# circular: tuple imports slice
lazy from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from _typeshed import SupportsRichComparison

    from poop.types._index import Index
    from poop.types.boolean import Boolean


class Slice(_OrderedMixin, Object, name="slice"):
    __slots__ = ("_start", "_step", "_stop")

    def __init__(
        self,
        start: Index | NoneClass | None = None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> None:
        self._start: Index | None = _coerce(start)
        self._stop: Index | None = _coerce(stop)
        self._step: Index | None = _coerce(step)

    @property
    def start(self) -> Index | NoneClass:
        return self._start if self._start is not None else none

    @property
    def stop(self) -> Index | NoneClass:
        return self._stop if self._stop is not None else none

    @property
    def step(self) -> Index | NoneClass:
        return self._step if self._step is not None else none

    def _py_slice(self) -> slice:
        # The components go in as they are: `slice` takes any object, and the
        # sequence being sliced resolves each through `__index__`, which Int
        # answers. Reading `._value` here would refuse a Boolean component and
        # leak `#_value` for anything else.
        return slice(self._start, self._stop, self._step)

    def indices(self, length: Index) -> Tuple:
        # Through the checked slice: CPython's `indices` answers `slice
        # indices must be integers or None or have an __index__ method` for a
        # non-int bound, the exact sentence `_resolve_py_slice` replaces one
        # message over.
        start, stop, step = self._checked_py_slice().indices(
            an_int(length, "indices", "length")
        )
        return Tuple(Int(start), Int(stop), Int(step))

    def _checked_py_slice(self) -> slice:
        """`_py_slice`, with each bound confirmed to be an index.

        Checked here rather than left to the sequence, which answers `slice
        indices must be integers or None or have an __index__ method` —
        naming subscripting and a dunder POOP bans in the same breath, one
        step after the receiver that would have said which message was sent.
        """
        resolved = self._py_slice()
        for bound in (resolved.start, resolved.stop, resolved.step):
            if bound is not None and not hasattr(bound, "__index__"):
                raise mirrors.TypeError(
                    f"slice bounds must be int, got a {type(bound).__name__}"
                )
        return resolved

    def _fields(self) -> tuple[Index | None, Index | None, Index | None]:
        return (self._start, self._stop, self._step)

    def __eq__(self, other: object) -> Boolean:
        # Tuple equality, as CPython's own `slice` compares: `None` equals only
        # `None`, and identity short-circuits before `==` is asked.
        if not isinstance(other, Slice):
            return unequal(other)
        return to_boolean(self._fields() == other._fields())

    @override
    def _compare(
        self,
        other: object,
        op: Callable[[SupportsRichComparison, SupportsRichComparison], object],
    ) -> Boolean:
        if not isinstance(other, Slice):
            return NotImplemented
        return to_boolean(op(self._fields(), other._fields()))

    def __hash__(self) -> int:
        return hash(self._fields())

    def __str__(self) -> str:
        # Mirror Python's `repr(slice(...))` exactly: lowercase `slice`,
        # always emit all three components (None becomes the literal `None`).
        return (
            f"slice({_field_str(self._start)}, {_field_str(self._stop)}, "
            f"{_field_str(self._step)})"
        )


def _resolve_py_slice(
    start_or_slice: Index | Slice | NoneClass | None,
    stop: Index | NoneClass | None,
    step: Index | NoneClass | None,
) -> slice:
    """The native slice a sequence `slice(...)` message resolves to.

    A Slice argument is used directly; the Int form is routed through Slice so
    a POOP `none` stop/step (from a `None` literal) means open-ended, like
    Python's obj[2:]. Shared by the `slice` messages of List, Tuple, Str,
    Bytes, ByteArray and Range.
    """
    if isinstance(start_or_slice, Slice):
        # Refused, not ignored: answering the slice alone would drop the `4`
        # of `xs.slice(slice(1, 3), 4)` without a word.
        if not (_is_absent(stop) and _is_absent(step)):
            raise mirrors.TypeError(
                "#slice takes a slice or bounds, not both — "
                "write .slice(slice(1, 3)) or .slice(1, 3)"
            )
        return start_or_slice._checked_py_slice()
    return Slice(start_or_slice, stop, step)._checked_py_slice()


def _coerce(value: Index | NoneClass | None) -> Index | None:
    return None if _is_absent(value) else value


def _field_str(value: Index | None) -> str:
    """A component as it is displayed — `repr`, like every other container.

    `__init__` takes its components as they are (`_py_slice` says why: `slice`
    accepts any object, and the sequence being sliced resolves each one), so a
    non-`Int` component is constructible and only refused on use. Reading it
    with `str` would display `slice(None, "a", None)` as `slice(None, a, None)`
    — the *name* `a`, read back as source — and `slice(None, "", None)` as
    `slice(None, , None)`, which is not source at all. `List`, `Tuple` and
    `Dict` all build their displayed form from `repr` of each element; for the
    integers the two spellings agree.
    """
    return "None" if value is None else repr(value)
