"""POOP's hint for a syntax error, read off CPython's own report.

POOP parses with CPython's parser, so a syntax error arrives as CPython words
it. For most mistakes that sentence is right. For the ones POOP itself
invites it says nothing about the fix, or recommends a construct POOP bans:
`1.print()` answers `invalid decimal literal`.

`hinted` reads the three things a `SyntaxError` carries — its sentence, the
offending line and the offset into it — and answers the sentence to show, or
`None` to keep CPython's. Every family tests the sentence first, so one that
CPython rewords stops matching and its own text is shown, which is what the
reader had before (`doc/adr/0086-a-syntax-error-is-hinted-from-cpython-s-own-report.md`).
"""

import keyword
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

# The validators' own sentence for a construct, or `None` when they have
# none: how a hint speaks for a validator without copying it.
type Explain = Callable[[str], str | None]

# A decimal integer literal at the end of the text, not the tail of a name or
# of a float.
_DECIMAL_LITERAL = re.compile(r"(?<![\w.])\d[\d_]*$")
_DOT_THEN_NAME = re.compile(r"\.([^\W\d]\w*)")
_LAST_WORD = re.compile(r"\w+$")
# What a minus follows when it is the sign of a literal and not a subtraction.
_BEFORE_A_SIGN = frozenset("=([{,:;+-*/%<>&|^~!@")


def _is_a_sign(preceding: str) -> bool:
    """Whether a `-` after `preceding` negates what follows it.

    After nothing, an operator, an opening bracket or a keyword it is a sign:
    `x = -1`, `f(-1)`, `lambda: -1`, `y if -1`. After a value it subtracts:
    `a - 1`, `f(a) - 1`.
    """
    stripped = preceding.rstrip()
    if not stripped or stripped[-1] in _BEFORE_A_SIGN:
        return True
    word = _LAST_WORD.search(stripped)
    return word is not None and keyword.iskeyword(word.group())


def _a_message_to_a_number(msg: str, before: str, at: str) -> str | None:
    # `1.print()`: CPython reads `1.` as the start of a float and stops at the
    # name. The offset is at the dot.
    if msg != "invalid decimal literal":
        return None
    selector = _DOT_THEN_NAME.prefixmatch(at)
    literal = _DECIMAL_LITERAL.search(before)
    if selector is None or literal is None:
        return None
    number = literal.group()
    preceding = before[: literal.start()]
    if preceding.endswith("-") and _is_a_sign(preceding[:-1]):
        number = f"-{number}"
    return (
        f"{msg} — a number takes a message in parentheses: "
        f"({number}).{selector.group(1)}(…)"
    )


# `Missing parentheses in call to 'print'. Did you mean print(...)?` — what
# CPython says for the two statements Python 2 had, `print` and `exec`.
_LEGACY_STATEMENT = re.compile(r"^Missing parentheses in call to '(\w+)'\.")


def _a_legacy_statement(msg: str, explain: Explain | None) -> str | None:
    # CPython recommends the call, which a validator refuses: the reader
    # would add the parentheses and be told no a second time. Answered with
    # what that second refusal says.
    statement = _LEGACY_STATEMENT.prefixmatch(msg)
    if statement is None or explain is None:
        return None
    return explain(statement.group(1))


def hinted(exc: SyntaxError, explain: Explain | None = None) -> str | None:
    """The sentence to show for `exc`, or `None` to keep CPython's."""
    if exc.text is None or exc.offset is None:
        return None
    before, at = exc.text[: exc.offset - 1], exc.text[exc.offset - 1 :]
    return _a_message_to_a_number(exc.msg, before, at) or _a_legacy_statement(
        exc.msg, explain
    )
