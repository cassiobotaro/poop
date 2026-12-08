"""`Keyword`, the injected class that mirrors Python's `keyword` module.

Built as `String` is
(`doc/adr/0270-keyword-is-an-injected-class-mirroring-the-keyword-module.md`):
`kwlist` and `softkwlist` are attributes, each a `list` of `str`s, and
`iskeyword` and `issoftkeyword` are messages of the class that answer a
`bool`. The lists are the Python 3.15 grammar's, which POOP reads.
"""

import keyword
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import text_like
from poop.types.boolean import to_boolean
from poop.types.list import List
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Iterable

    from poop.types.boolean import Boolean


def _words(natives: Iterable[str]) -> List:
    return List(*(Str(n) for n in natives))


@final
class Keyword(Object, name="Keyword"):
    """Python's `keyword`, as a class: `Keyword.iskeyword("class")`.

    Every name in Python 3.15's `keyword.__all__`.
    `tests/test_types/test_keyword.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    kwlist = _words(keyword.kwlist)
    softkwlist = _words(keyword.softkwlist)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Keyword has no instances — send its functions to the class, "
            'as in Keyword.iskeyword("class")'
        )

    @staticmethod
    def iskeyword(s: Str) -> Boolean:
        return to_boolean(keyword.iskeyword(text_like(s, "iskeyword", "a str", (str,))))

    @staticmethod
    def issoftkeyword(s: Str) -> Boolean:
        return to_boolean(
            keyword.issoftkeyword(text_like(s, "issoftkeyword", "a str", (str,)))
        )
