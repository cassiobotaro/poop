"""`Pickletools`, the injected class that mirrors Python's `pickletools` module.

Built as `Keyword` is
(`doc/adr/0199-pickletools-is-an-injected-class-mirroring-the-pickletools-module.md`):
`dis`, `genops` and `optimize` are messages of the class. A pickle is the
`bytes` `Pickle.dumps` answers. `genops` answers a `list` of `(name, arg,
pos)` tuples, where Python's generator yields an `OpcodeInfo` first, since a
program has no `OpcodeInfo` to read and POOP has no generators.
"""

import pickletools
from typing import IO, TYPE_CHECKING, Never, cast, final

from poop.types import mirrors
from poop.types._argument import an_int, bytes_like
from poop.types._bridge import to_poop
from poop.types._filelike import filelike
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._unwrap import _is_absent
from poop.types.bytes import Bytes
from poop.types.file import File
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.none import NoneClass


def _pickle(value: object, selector: str) -> bytes:
    return bytes(bytes_like(value, selector))


def _out(value: object) -> IO[str] | None:
    if _is_absent(value):
        return None
    if isinstance(value, File) and not value._binary:
        return cast("IO[str]", value._file)
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        "#dis's out must be a file opened as text or none, "
        f"got {article(type(value).__name__)}"
    )


def _read[R](fn: Callable[[], R]) -> R:
    """`fn`'s answer, with a pickle `pickletools` cannot read refused as a `ValueError`.

    `pickletools`' sentences name the pickle, never a call: `pickle exhausted
    before seeing STOP`.
    """
    try:
        return fn()
    except ValueError as exc:
        reraise_programs_own(exc)
        raise mirrored_value_error(exc) from None


@final
class Pickletools(Object, name="Pickletools"):
    """Python's `pickletools`, as a class: `Pickletools.dis(Pickle.dumps(xs))`.

    Every name in Python 3.15's `pickletools.__all__`.
    `tests/test_types/test_pickletools.py` holds the class to it.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Pickletools has no instances — send its functions to the class, "
            "as in Pickletools.dis(Pickle.dumps(xs))"
        )

    @staticmethod
    def dis(
        pickle: object,
        out: object = None,
        indentlevel: object = 4,
        annotate: object = 0,
    ) -> NoneClass:
        data = _pickle(pickle, "dis")
        file = _out(out)
        indent = an_int(indentlevel, "dis", "indentlevel")
        notes = an_int(annotate, "dis", "annotate")
        _read(lambda: pickletools.dis(data, file, None, indent, notes))
        return none

    @staticmethod
    def genops(pickle: object) -> List:
        data = _pickle(pickle, "genops")
        ops = _read(lambda: list(pickletools.genops(data)))
        # `pos` is none only for a file that cannot tell where it is; a pickle
        # here is always `bytes`.
        return List(
            *(
                Tuple(Str(op.name), to_poop(arg), Int(cast("int", pos)))
                for op, arg, pos in ops
            )
        )

    @staticmethod
    def optimize(p: object) -> Bytes:
        data = _pickle(p, "optimize")
        return Bytes(_read(lambda: pickletools.optimize(data)))
