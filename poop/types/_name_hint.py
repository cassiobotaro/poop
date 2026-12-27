"""The hint an uncaught `NameError` carries: the name the program likely meant.

CPython's traceback ends a misspelt name's line with `Did you mean: 'total'?`,
and a module's not imported with `Did you forget to import 'math'?`. POOP
imports nothing, so the second names the class that holds the module
(`doc/adr/0342-a-name-not-defined-is-hinted-in-the-report.md`).
"""

import traceback
from typing import TYPE_CHECKING

# startup: only a program that fails for a name needs them
lazy import difflib

from poop.types._message import withheld_builtin
from poop.types._selectors import is_message
lazy from poop.transformers import RESERVED_NAMES
lazy from poop.validators.no_import import in_scope_as

if TYPE_CHECKING:
    from types import FrameType


def _innermost(exc: BaseException) -> FrameType | None:
    frames = [frame for frame, _ in traceback.walk_tb(exc.__traceback__)]
    return frames[-1] if frames else None


def name_hint(exc: BaseException, namespace: dict[str, object]) -> str | None:
    """What the program likely meant by the name `exc` did not find, or `None`.

    Only for a name a program's own frame read: one a program raises itself
    carries no name, and one from inside a mirror is not the program's.
    """
    if type(exc) is not NameError or not isinstance(exc.name, str):
        return None
    name = exc.name
    frame = _innermost(exc)
    if (
        frame is None
        or frame.f_globals is not namespace
        or not is_message(name)
        or withheld_builtin(name) is not None
    ):
        return None
    if (module := in_scope_as(name)) is not None:
        return module
    known = sorted(
        each
        for each in {*frame.f_locals, *namespace, *RESERVED_NAMES}
        if is_message(each)
    )
    same = [each for each in known if each.lower() == name.lower()]
    # 0.7 for the reason `_selectors.explain` gives: a wrong guess costs more
    # than none.
    close = same or difflib.get_close_matches(name, known, n=1, cutoff=0.7)
    return f"did you mean {close[0]}?" if close else None
