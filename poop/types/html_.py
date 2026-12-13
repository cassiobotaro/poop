"""`Html`, the injected class that mirrors Python's `html` module.

Built as `Textwrap` is
(`doc/adr/0150-html-is-an-injected-class-mirroring-the-html-module.md`): its
two functions are messages of the class, under `html`'s names and with
`html`'s parameters. Python's `str` has no `escape`, so neither is a message
of the text.
"""

import html
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._message import article
from poop.types._unwrap import as_flag
from poop.types.object import Object
from poop.types.string import Str
from poop.types.text_wrapper import a_str
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    type Flag = Boolean | bool


def _flag(value: object, selector: str, role: str) -> bool:
    # CPython takes any value as a truth value; POOP has no truthiness, so a
    # flag is a `bool`, as `Json.dumps`'s are.
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


@final
class Html(Object, name="Html"):
    """Python's `html`, as a class: `Html.escape("<b>")`.

    Every name in Python 3.15's `html.__all__`. `html.parser` and
    `html.entities` are modules of their own and are left out.
    `tests/test_types/test_html.py` holds the class to `html.__all__`, so a
    function a later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Html has no instances — send its functions to the class, "
            'as in Html.escape("<b>")'
        )

    @staticmethod
    def escape(s: Str, quote: Flag = True) -> Str:
        return Str(html.escape(a_str(s, "escape"), _flag(quote, "escape", "quote")))

    @staticmethod
    def unescape(s: Str) -> Str:
        return Str(html.unescape(a_str(s, "unescape")))
