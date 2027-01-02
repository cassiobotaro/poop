"""`Termios`, the injected class that mirrors Python's `termios` module.

The functions are Python's own, sent through the bridge `Socket` uses, and a
descriptor is an `int` or any object that answers `fileno`. The attributes of a
terminal are the `list` Python answers, a copy the program changes and hands
back (`doc/adr/0367-termios-mirrors-python-s-termios-module.md`).
"""

import termios
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop
from poop.types._error_fields import copied
from poop.types._network import refuse_instances
from poop.types._raised import reraise_programs_own
from poop.types._watched import descriptor
from poop.types.exceptions import module_mirror
from poop.types.object import Object
from poop.types.socket_ import bridge_sent

if TYPE_CHECKING:
    from collections.abc import Callable

error = module_mirror(termios.error, "Exception")

# What Python says of a `list` or a pair of the wrong shape, by a part of its
# sentence, and what POOP says: naming the kinds sent would not say what is wrong.
_SHAPES = {
    "must be 7 element list": "#tcsetattr's attributes must be a list of 7, "
    "as #tcgetattr answers",
    "attributes[6] must be": "#tcsetattr's attributes must hold at 6 the list of "
    f"{termios.NCCS} control characters #tcgetattr answers",
    "elements of attributes must be": "#tcsetattr's control characters must be "
    "ints or bytes of length 1",
    "must be a two-item sequence": "#tcsetwinsize's winsize must be two ints, "
    "the rows and the columns",
}


def terminal_sent(
    name: str,
    fn: Callable[..., object],
    owner: str,
    *args: object,
    **kwargs: Any,  # noqa: ANN401 — handed to the native
) -> Any:  # noqa: ANN401 — a POOP value of any class
    """`fn`'s answer as POOP's, a refusal of the terminal's raised as `error`."""

    def call(*natives: object, **named: object) -> object:
        named = {key: descriptor(value) for key, value in named.items()}
        try:
            return fn(*map(descriptor, natives), **named)
        except TypeError as exc:
            reraise_programs_own(exc)
            said = next(
                (ours for part, ours in _SHAPES.items() if part in str(exc)), None
            )
            if said is None:
                raise
            raise _Shape(said) from None

    try:
        return bridge_sent(name, call, *args, owner=owner, **kwargs)
    except _Shape as exc:
        reraise_programs_own(exc)
        raise mirrors.TypeError(str(exc)) from None
    except termios.error as exc:
        reraise_programs_own(exc)
        raise copied(error, exc) from None


class _Shape(Exception):
    """A refusal already worded, which the bridge is not to word again."""


def _function(name: str, owner: str) -> staticmethod[..., object]:
    fn = getattr(termios, name)

    def send(*args: object, **kwargs: object) -> object:
        return terminal_sent(name, fn, owner, *args, **kwargs)

    send.__name__ = name
    send.__qualname__ = f"{owner}.{name}"
    send.__doc__ = f"Python's `termios.{name}`, as Python's answers it."
    return staticmethod(send)


def names(owner: str) -> dict[str, object]:
    """Every public name of `termios`, as `owner` answers it.

    Read off the module: a platform has the constants its terminals know.
    """
    found: dict[str, object] = {"error": error}
    for name in dir(termios):
        if name.isupper():
            found[name] = to_poop(getattr(termios, name))
        elif name.startswith("tc"):
            found[name] = _function(name, owner)
    return found


@final
class Termios(Object, name="Termios"):
    """Python's `termios`, as a class: `Termios.tcgetattr(Sys.stdin)`.

    `tests/test_types/test_termios.py` holds the class to every public name of
    Python's module.
    """

    __slots__ = ()

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        refuse_instances("Termios", "Termios.tcgetattr(Sys.stdin)")

    locals().update(names("Termios"))
