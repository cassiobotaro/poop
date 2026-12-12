"""What `encode` and `decode` accept: every encoding and handler Python has.

The names are checked for their kind before CPython reads them, since CPython
lowercases an encoding it is handed, and a non-text one would answer `'int'
object has no attribute 'lower'`, the wrapper naming the Python method it
happens to call. Past that, CPython decides: an unknown encoding is its
`LookupError`, and text an encoding cannot carry its `UnicodeEncodeError` or
`UnicodeDecodeError`, raised with its sentence and caught as their mirrors
(`doc/adr/0297-text-is-coded-in-every-encoding-python-has.md`).
"""

from poop.types import mirrors
from poop.types._argument import text_like


def encoding_name(name: object, selector: str) -> str:
    """`name` as the text CPython's codec registry reads, or a POOP refusal.

    `selector` is the message the reader sent (`encode` or `decode`), so the
    refusal names the spelling in the program rather than this shared helper.
    """
    return text_like(name, selector, "a str", (str,))


def handler_name(name: object, selector: str) -> str:
    """`name` as the error handler CPython reads, or a POOP refusal.

    A non-string is a `TypeError` about the argument's kind; a name CPython
    has no handler for is its own `LookupError`, raised when the handler is
    first needed, as in Python.
    """
    return text_like(name, selector, "a str", (str,))


def _not_text(exc: LookupError, name: str, selector: str) -> Exception:
    """CPython's refusal of a codec that is no text encoding, in POOP's words.

    CPython's sentence advises `codecs.encode()`, a call; POOP's names the
    message that takes any codec.
    """
    if "is not a text encoding" not in str(exc):
        return exc
    return mirrors.LookupError(
        f"{name!r} is not a text encoding — the Codecs message {selector} "
        "takes any codec"
    )


def encoded(text: str, encoding: object, errors: object) -> bytes:
    """`text` as bytes, with both arguments checked for their kind."""
    name = encoding_name(encoding, "encode")
    try:
        return text.encode(name, handler_name(errors, "encode"))
    except LookupError as exc:
        raise _not_text(exc, name, "encode") from None


def decoded(data: bytes | bytearray, encoding: object, errors: object) -> str:
    """`data` as text, with both arguments checked for their kind."""
    name = encoding_name(encoding, "decode")
    try:
        return data.decode(name, handler_name(errors, "decode"))
    except LookupError as exc:
        raise _not_text(exc, name, "decode") from None
