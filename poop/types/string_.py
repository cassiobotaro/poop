"""`String`, the injected class that mirrors Python's `string` module.

The fourth stdlib module a program reaches
(`doc/adr/0102-string-is-an-injected-class-mirroring-the-string-module.md`),
built as `Math` is: its nine constants are attributes, `capwords` is a message
of the class, and its two classes, `Formatter` and `Template`, are attributes.
Named `String` rather than `Str` or `str`: `str` is the type of every string
value, and the module is not that type.
"""

import string
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import text_like
from poop.types._unwrap import _is_absent
from poop.types.formatter import Formatter
from poop.types.object import Object
from poop.types.string import Str
from poop.types.template import Template

if TYPE_CHECKING:
    from poop.types.none import NoneClass


@final
class String(Object, name="String"):
    """Python's `string`, as a class: `String.digits`, `String.capwords(s)`.

    `tests/test_types/test_string_module.py` holds the class to
    `string.__all__`, so a name a later Python adds fails the suite instead of
    going unmirrored.
    """

    __slots__ = ()

    ascii_letters = Str(string.ascii_letters)
    ascii_lowercase = Str(string.ascii_lowercase)
    ascii_uppercase = Str(string.ascii_uppercase)
    digits = Str(string.digits)
    hexdigits = Str(string.hexdigits)
    octdigits = Str(string.octdigits)
    punctuation = Str(string.punctuation)
    printable = Str(string.printable)
    whitespace = Str(string.whitespace)

    Formatter = Formatter
    Template = Template

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "String has no instances — send its functions to the class, "
            'as in String.capwords("hello world")'
        )

    @staticmethod
    def capwords(s: Str, sep: Str | NoneClass | None = None) -> Str:
        text = text_like(s, "capwords", "a str", (str,))
        if _is_absent(sep):
            return Str(string.capwords(text))
        separator = text_like(sep, "capwords", "a str", (str,))
        if not separator:
            raise mirrors.ValueError("#capwords expects a non-empty separator")
        return Str(string.capwords(text, separator))
