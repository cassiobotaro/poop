import builtins
import re
from typing import TYPE_CHECKING

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._iterator_base import _IteratorBase
from poop.types._raised import reraise_programs_own
from poop.types._unwrap import _unwrap_bool
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Iterable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.object import Object


_UNEVEN = re.compile(r"zip\(\) argument (\d+) is (shorter|longer) than argument")


def _together(items: tuple[Object, ...]) -> Tuple:
    return Tuple(*items)


def _refused(exc: ValueError) -> Exception | None:
    """`zip`'s strict mismatch worded as POOP, or `None` for any other error.

    CPython answers `zip() argument 2 is shorter than argument 1`: the builtin
    spelled as the call `a.zip(b)` substitutes, with its arguments numbered
    from the receiver on. The position among the collections being zipped is
    the same number in both spellings.
    """
    uneven = _UNEVEN.match(str(exc))
    if uneven is None:
        return None
    position, how = uneven.groups()
    if how == "shorter":
        return mirrors.ValueError(
            f"zip is strict: collection {position} ran out while "
            "collection 1 still had elements"
        )
    return mirrors.ValueError(
        f"zip is strict: collection {position} still had elements "
        "when collection 1 ran out"
    )


class Zip(_IteratorBase[Tuple], name="zip", iterating="the collection"):
    __slots__ = ()

    def __init__(
        self, *sources: object, strict: Boolean | NoneClass | None = None
    ) -> None:
        items: list[Iterable[Object]] = [
            a_collection(source, "zip") for source in sources
        ]
        super().__init__(
            map(_together, builtins.zip(*items, strict=_unwrap_bool(strict, False)))
        )

    def _pull(self) -> Tuple:
        try:
            return super()._pull()
        except ValueError as exc:
            reraise_programs_own(exc)
            raise (_refused(exc) or exc) from None
