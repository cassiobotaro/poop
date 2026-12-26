"""What names a file: a `str`, a `bytes`, a path, or anything that answers one.

Python's `open`, `os`, `pathlib` and the rest take any object with an
`__fspath__`: a `DirEntry` of `Os.scandir`, or an object of a program's class.
Each function that takes a path reads its argument through here first.
"""

from typing import Any

from poop.types import mirrors
from poop.types._message import article
from poop.types._raw import _faithful
lazy from poop.types._bridge import to_poop
lazy from poop.types.path_ import PurePath


def pathed(value: object) -> object:
    """`value`, or the `str` or `bytes` its `__fspath__` names the file by."""
    kind: Any = type(value)
    if isinstance(value, PurePath) or not hasattr(kind, "__fspath__"):
        return value
    raw = _faithful(kind.__fspath__(value))
    if not isinstance(raw, str | bytes):
        raise mirrors.TypeError(
            f"{article(kind.__name__)} names a file by a str or a bytes, "
            f"and answered {article(type(raw).__name__)}"
        )
    return to_poop(raw)
