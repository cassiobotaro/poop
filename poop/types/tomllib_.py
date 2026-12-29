"""`Tomllib`, the injected class that mirrors Python's `tomllib` module.

Built as `Json` is
(`doc/adr/0122-tomllib-is-an-injected-class-mirroring-the-tomllib-module.md`):
its functions are messages of the class, under `tomllib`'s names and with
`tomllib`'s parameters. `load` reads the binary `File` that `Path.open`
answers, and every TOML value answers as the POOP value of its Python type,
dates and times included.
"""

import io
import tomllib
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._bridge import to_poop
from poop.types._error_fields import built, copied
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._raw import _faithful
from poop.types._unwrap import _is_absent
from poop.types.dict import Dict
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.list import List
from poop.types.object import Object
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass

    type Parser = Callable[[Str], object] | NoneClass | None


TOMLDecodeError = module_mirror(
    tomllib.TOMLDecodeError,
    "ValueError",
    built(tomllib.TOMLDecodeError, "msg", "doc", "pos", "lineno", "colno"),
)


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Dict:
    """`fn`'s table as a POOP `dict`, with a refusal raised as its mirror.

    `tomllib`'s sentences name the document, never a call (`Expected '=' after
    a key in a key/value pair (at line 1, column 3)`), so they pass through
    unchanged (ADR 38); only the class becomes the one `except_` catches.
    """
    try:
        table = fn(*args, **kwargs)
    except tomllib.TOMLDecodeError as exc:
        reraise_programs_own(exc)
        raise copied(TOMLDecodeError, exc) from None
    except ValueError as exc:
        # A file closed before `load` reads it.
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None
    return to_poop(table)


def _parse_float(value: object, selector: str) -> Callable[[str], object]:
    """`parse_float` as `tomllib` calls it: a native `str` in, a value out."""
    if _is_absent(value):
        return float
    block = a_block(
        value,
        selector,
        "a block as its parse_float",
        spelt="parse_float=lambda text: …",
    )

    def parsed(text: str) -> object:
        value = block(Str(text))
        # `tomllib` looks for a native one, which a `Dict` is not.
        if isinstance(value, (Dict, List)):
            raise mirrors.ValueError("parse_float must not return dicts or lists")
        return value

    return parsed


@final
class Tomllib(Object, name="Tomllib"):
    """Python's `tomllib`, as a class: `Tomllib.loads('a = 1')`.

    Every name in Python 3.15's `tomllib.__all__`.
    `tests/test_types/test_tomllib.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    TOMLDecodeError = TOMLDecodeError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Tomllib has no instances — send its functions to the class, "
            "as in Tomllib.loads('a = 1')"
        )

    @staticmethod
    def loads(s: Str, /, *, parse_float: Parser = None) -> Dict:
        raw = _faithful(s)
        if not isinstance(raw, str):
            raise mirrors.TypeError(
                f"#loads expects a str, got {article(type(s).__name__)}"
            )
        return answer(
            tomllib.loads, raw, parse_float=_parse_float(parse_float, "loads")
        )

    @staticmethod
    def load(fp: File, /, *, parse_float: Parser = None) -> Dict:
        native: Any = fp._file if isinstance(fp, File) and fp._binary else None
        if (own := filelike(fp, "read")) is not None:
            held = own.read()
            native = io.BytesIO(held) if isinstance(held, bytes) else None
        if native is None:
            raise mirrors.TypeError(
                "#load expects a file opened as bytes, "
                f'as in Path("config.toml").open("rb"), got {_kind(fp)}'
            )
        return answer(
            tomllib.load, native, parse_float=_parse_float(parse_float, "load")
        )


def _kind(value: object) -> str:
    if isinstance(value, File):
        return "a text file"
    return article(type(value).__name__)
