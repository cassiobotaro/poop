"""`Textwrap`, the injected class that mirrors Python's `textwrap` module.

Built as `Math` and `Statistics` are
(`doc/adr/0104-textwrap-is-an-injected-class-mirroring-the-textwrap-module.md`):
its functions are messages of the class, under `textwrap`'s names and with
`textwrap`'s parameters, and its class, `TextWrapper`, is an attribute. Python's
`str` has no `wrap` or `dedent`, so none of them is a message of the text.
"""

import textwrap
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_block, a_text, an_int
from poop.types._bridge import to_python
from poop.types._unwrap import _is_absent
from poop.types.list import List
from poop.types.object import Object
from poop.types.string import Str
from poop.types.text_wrapper import TextWrapper, a_str, answer, options

if TYPE_CHECKING:
    from poop.types.int import Int


@final
class Textwrap(Object, name="Textwrap"):
    """Python's `textwrap`, as a class: `Textwrap.fill(text, width=40)`.

    Every name in Python 3.15's `textwrap.__all__`.
    `tests/test_types/test_textwrap.py` holds the class to it, so a function a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    TextWrapper = TextWrapper

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Textwrap has no instances — send its functions to the class, "
            'as in Textwrap.fill("some text", width=40)'
        )

    # `wrap`, `fill` and `shorten` take `TextWrapper`'s settings as keywords,
    # as Python's take `**kwargs`.

    @staticmethod
    def wrap(text: Str, width: Int | None = None, **settings: object) -> List:
        natives = options("wrap", {"width": width, **settings})
        lines = answer(textwrap.wrap, a_str(text, "wrap"), **natives)
        return List(*(Str(line) for line in lines))

    @staticmethod
    def fill(text: Str, width: Int | None = None, **settings: object) -> Str:
        natives = options("fill", {"width": width, **settings})
        return Str(answer(textwrap.fill, a_str(text, "fill"), **natives))

    @staticmethod
    def shorten(text: Str, width: Int, **settings: object) -> Str:
        # `shorten` is a wrap to one line, so `max_lines` is not its to set.
        if "max_lines" in settings:
            raise mirrors.TypeError("#shorten takes no max_lines — it answers one line")
        natives = options("shorten", settings)
        return Str(
            answer(
                textwrap.shorten,
                a_str(text, "shorten"),
                an_int(width, "shorten", "width"),
                **natives,
            )
        )

    @staticmethod
    def dedent(text: Str) -> Str:
        return Str(textwrap.dedent(a_str(text, "dedent")))

    @staticmethod
    def indent(text: Str, prefix: Str, predicate: object = None) -> Str:
        source = a_str(text, "indent")
        pad = a_text(prefix, "indent", "prefix", "")
        if _is_absent(predicate):
            return Str(textwrap.indent(source, pad))
        block = a_block(predicate, "indent", param="line")

        def chosen(line: str) -> bool:
            return bool(to_python(block(Str(line))))

        return Str(textwrap.indent(source, pad, chosen))
