"""Which frames are POOP's or the standard library's, and not a program's."""

import sysconfig
from pathlib import Path

_POOP_DIR = str(Path(__file__).resolve().parent.parent)
_STDLIB_DIRS = tuple(
    {sysconfig.get_paths()["stdlib"], sysconfig.get_paths()["platstdlib"]}
)


def internal(filename: str) -> bool:
    """Whether a frame belongs to POOP or the standard library, not a program."""
    return filename.startswith((_POOP_DIR, *_STDLIB_DIRS, "<frozen "))
