"""What the mirrors of `pwd` and `grp` share: a question asked of the system's accounts."""

from typing import TYPE_CHECKING, Any

from poop.types import mirrors
from poop.types._os_bridge import called
from poop.types._raised import reraise_programs_own

if TYPE_CHECKING:
    from collections.abc import Callable


def looked_up(name: str, fn: Callable[..., Any], *args: object) -> Any:  # noqa: ANN401 — the native entry, or a list of them
    """`fn`'s native answer, an account that is not there raised as POOP's `KeyError`."""
    try:
        return called(name, fn, *args)
    except KeyError as exc:
        reraise_programs_own(exc)
        raise mirrors.KeyError(*exc.args) from None
