"""`<`, `<=`, `>` and `>=` for the wrappers that order by their payload.

`Str`, `Bytes`, `ByteArray`, `List` and `Tuple` share the four, which differ by
one character. Written once, they also hold the cross-type rule in one place:
ordering `bytes` against `bytearray` — which CPython allows in both directions,
like `==` and `+` — is a group both classes declare, not four methods in each.

The payload is the one `_ValueEqMixin` already compares (`_eq_attr`). The
comparable set is narrower than equality's, though, so it is its own group:
`memoryview` compares *equal* to `bytes` by value and does not order against
it, in CPython as here. `bytearray` alone orders against a `memoryview` or an
`array`, and answers for either side.
"""

import operator
from typing import TYPE_CHECKING, ClassVar

from poop.types._mixin import _Mixin
from poop.types.boolean import to_boolean

if TYPE_CHECKING:
    from collections.abc import Callable

    from _typeshed import SupportsRichComparison

    from poop.types.boolean import Boolean


class _OrderedMixin(_Mixin):
    __slots__ = ()  # empty, as `_Mixin` says every mixin's must be

    _eq_attr: ClassVar[str]
    # Wrappers sharing a non-None group order against each other, as `bytes`
    # and `bytearray` do. Anything else is a foreign operand: the comparison
    # answers `NotImplemented` and CPython raises the refusal POOP rewords.
    _order_group: ClassVar[str | None] = None

    def _ordered_with(self, other: object) -> bool:
        if isinstance(other, type(self)):
            return True
        group = self._order_group
        return group is not None and group == getattr(other, "_order_group", None)

    def _compare(
        self,
        other: object,
        op: Callable[[SupportsRichComparison, SupportsRichComparison], object],
    ) -> Boolean:
        if not self._ordered_with(other):
            return NotImplemented
        attr = self._eq_attr
        return to_boolean(op(getattr(self, attr), getattr(other, attr)))

    def __lt__(self, other: object) -> Boolean:
        return self._compare(other, operator.lt)

    def __le__(self, other: object) -> Boolean:
        return self._compare(other, operator.le)

    def __gt__(self, other: object) -> Boolean:
        return self._compare(other, operator.gt)

    def __ge__(self, other: object) -> Boolean:
        return self._compare(other, operator.ge)
