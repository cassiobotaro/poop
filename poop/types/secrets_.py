"""`Secrets`, the injected class that mirrors Python's `secrets` module.

Built as `Random` is
(`doc/adr/0112-secrets-is-an-injected-class-mirroring-the-secrets-module.md`):
its functions are messages of the class, under `secrets`'s names and with
`secrets`'s parameters, and its constant is an attribute. Each message calls
`secrets` itself, so a token comes from the operating system's source, as
Python's does, and never from `Random`'s seedable generator.
"""

import secrets
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._message import article
from poop.types._unwrap import _is_absent, _searched
from poop.types.boolean import to_boolean
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.object import Object
from poop.types.random_ import _answer, _non_negative, _population
from poop.types.string import Str

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass

    type Absent = NoneClass | None


def _nbytes(value: object, selector: str) -> int | None:
    # CPython answers `size cannot be negative`, naming neither the message
    # nor the argument; an absent count is `secrets`'s own default.
    if _is_absent(value):
        return None
    return _non_negative(value, selector, "nbytes")


def _digest(value: object) -> str | bytes | bytearray | memoryview | None:
    raw = _searched(value)
    if isinstance(raw, (str, bytes, bytearray, memoryview)):
        return raw
    return None


@final
class Secrets(Object, name="Secrets"):
    """Python's `secrets`, as a class: `Secrets.token_hex(16)`.

    Every function in Python 3.15's `secrets.__all__` and its one constant,
    `DEFAULT_ENTROPY`. `SystemRandom` is left out: it is `random`'s class,
    which `Random` leaves out too. `tests/test_types/test_secrets.py` holds the
    class to `secrets.__all__`, so a function a later Python adds fails the
    suite instead of going unmirrored.
    """

    __slots__ = ()

    DEFAULT_ENTROPY = Int(secrets.DEFAULT_ENTROPY)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Secrets has no instances — send its functions to the class, "
            "as in Secrets.token_hex(16)"
        )

    # Random numbers.

    @staticmethod
    def choice(seq: Object) -> object:
        return _answer(secrets.choice, _population(seq, "choice"))

    @staticmethod
    def randbelow(exclusive_upper_bound: Int) -> Int:
        # CPython: `Upper bound must be positive.`
        bound = an_int(exclusive_upper_bound, "randbelow", "exclusive_upper_bound")
        if bound <= 0:
            raise mirrors.ValueError(
                f"#randbelow's exclusive_upper_bound must be positive, got {bound}"
            )
        return Int(secrets.randbelow(bound))

    @staticmethod
    def randbits(k: Int) -> Int:
        return Int(secrets.randbits(_non_negative(k, "randbits", "k")))

    # Generating tokens.

    @staticmethod
    def token_bytes(nbytes: Int | Absent = None) -> Bytes:
        return Bytes(secrets.token_bytes(_nbytes(nbytes, "token_bytes")))

    @staticmethod
    def token_hex(nbytes: Int | Absent = None) -> Str:
        return Str(secrets.token_hex(_nbytes(nbytes, "token_hex")))

    @staticmethod
    def token_urlsafe(nbytes: Int | Absent = None) -> Str:
        return Str(secrets.token_urlsafe(_nbytes(nbytes, "token_urlsafe")))

    # Other functions.

    @staticmethod
    def compare_digest(a: Object, b: Object, /) -> Boolean:
        left, right = _digest(a), _digest(b)
        if (
            left is None
            or right is None
            or isinstance(left, str) != isinstance(right, str)
        ):
            kinds = f"{article(type(a).__name__)} and {article(type(b).__name__)}"
            raise mirrors.TypeError(
                f"#compare_digest expects two strs or two bytes, got {kinds}"
            )
        # CPython: `comparing strings with non-ASCII characters is not
        # supported`, true but silent on which message refused.
        if isinstance(left, str) and not (left.isascii() and str(right).isascii()):
            raise mirrors.TypeError("#compare_digest compares ASCII strs only")
        return to_boolean(secrets.compare_digest(left, right))  # ty: ignore[no-matching-overload]
