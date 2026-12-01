import ast
from typing import TYPE_CHECKING

from poop.errors import ParseError
from poop.syntax_hints import hinted

if TYPE_CHECKING:
    from poop.syntax_hints import Explain


def parse(
    source: str, filename: str = "<unknown>", explain: Explain | None = None
) -> ast.Module:
    try:
        return ast.parse(source, filename=filename, mode="exec")
    except SyntaxError as exc:
        raise parse_error(exc, explain) from exc


def parse_error(exc: SyntaxError, explain: Explain | None = None) -> ParseError:
    """The `ParseError` for `exc`, hinted when the mistake is one POOP invites.

    One function for both places a program is read: `parse`, for a file, `-c`
    and standard input, and the REPL, which asks `codeop` whether an input is
    complete and gets the `SyntaxError` itself. `explain` is how a hint quotes
    a validator; without it, a hint that needs one keeps CPython's sentence.
    """
    return ParseError.from_syntax_error(exc, hinted(exc, explain))
