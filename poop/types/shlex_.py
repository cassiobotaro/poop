"""`Shlex`, the injected class that mirrors Python's `shlex` module.

Built as `Textwrap` is
(`doc/adr/0133-shlex-is-an-injected-class-mirroring-the-shlex-module.md`): its
functions are messages of the class, under `shlex`'s names and with `shlex`'s
parameters. Python's `str` has no `split` that reads quotes, so none of them
is a message of the text. The `shlex` lexer class is left out.
"""

import shlex
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import a_collection
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import as_flag
from poop.types.list import List
from poop.types.object import Object
from poop.types.string import Str
from poop.types.text_wrapper import a_str
lazy from poop.types.boolean import Boolean

if TYPE_CHECKING:
    type Flag = Boolean | bool


def _flag(value: object, selector: str, role: str) -> bool:
    # CPython takes any value as a truth value; POOP has no truthiness.
    flag = as_flag(value)
    if flag is not None:
        return flag
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a bool, got {article(type(value).__name__)}"
    )


def _words(value: object) -> list[str]:
    # CPython's refusal comes from the `re` search `quote` runs, `expected
    # string or bytes-like object, got 'int'`, which names neither the
    # message nor the element.
    words = []
    for word in a_collection(value, "join"):
        if not isinstance(word, Str):
            raise mirrors.TypeError(
                f"#join's split_command must hold strs, "
                f"got {article(type(word).__name__)}"
            )
        words.append(word._value)
    return words


@final
class Shlex(Object, name="Shlex"):
    """Python's `shlex`, as a class: `Shlex.split("cp 'my file' dest")`.

    Every function in Python 3.15's `shlex.__all__`. The `shlex` class, a
    lexer read one token at a time, is left out: `split` is the lexer run to
    the end. `tests/test_types/test_shlex.py` holds the class to
    `shlex.__all__`, so a function a later Python adds fails the suite
    instead of going unmirrored.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Shlex has no instances — send its functions to the class, "
            """as in Shlex.split("cp 'my file' dest")"""
        )

    @staticmethod
    def split(s: Str, comments: Flag = False, posix: Flag = True) -> List:
        # A text with an unclosed quote or a trailing backslash keeps `shlex`'s
        # own sentence (`No closing quotation`, `No escaped character`): it
        # names the fault in the text and no construct POOP forbids (ADR 38).
        try:
            words = shlex.split(
                a_str(s, "split"),
                comments=_flag(comments, "split", "comments"),
                posix=_flag(posix, "split", "posix"),
            )
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None
        return List(*(Str(word) for word in words))

    @staticmethod
    def quote(s: Str) -> Str:
        return Str(shlex.quote(a_str(s, "quote")))

    @staticmethod
    def join(split_command: Object) -> Str:
        return Str(shlex.join(_words(split_command)))
