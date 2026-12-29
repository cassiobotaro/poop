"""Where `#print` writes: standard output, or the file a program names.

`"hi".print(file=Sys.stderr)` writes where Python's `print("hi",
file=sys.stderr)` does (ADR 254). The file is a `File` opened as text, as
`Path("a.txt").open("w")`, `Io.StringIO()` or one of `Sys`'s streams;
absent, `#print` writes to the program's standard output.
"""

from typing import Any

# Lazy: `meta` and `object` import this module before the types it names exist.
lazy from poop.types import mirrors
lazy from poop.types._filelike import filelike
lazy from poop.types._message import article
lazy from poop.types._unwrap import _is_absent
lazy from poop.types.file import File


def print_target(value: object) -> Any:  # noqa: ANN401 — a text file of Python's, or none
    """The native text file behind `file`, `None` for standard output, or a refusal."""
    if _is_absent(value):
        return None
    if isinstance(value, File) and not value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#print's file must be a file opened as text, got {article(type(value).__name__)}"
    )
