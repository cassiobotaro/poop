import operator
from typing import TYPE_CHECKING, Any, Final

from poop.types._repeat import _repeat_count
from poop.types._sentinel import NOT_A_COUNT
from poop.types._unequal import programs_own, written_by_program

if TYPE_CHECKING:
    from collections.abc import Callable


# The method of the right operand that each operator asks for.
_ASKED: Final[dict[object, str]] = {
    operator.add: "__radd__",
    operator.sub: "__rsub__",
    operator.mul: "__rmul__",
    operator.truediv: "__rtruediv__",
    operator.floordiv: "__rfloordiv__",
    operator.mod: "__rmod__",
    operator.pow: "__rpow__",
    divmod: "__rdivmod__",
    operator.lt: "__gt__",
    operator.le: "__ge__",
    operator.gt: "__lt__",
    operator.ge: "__le__",
    operator.eq: "__eq__",
}


def answers_itself(other: object, op: object) -> bool:
    """Whether a program's `other`, on the right of `op`, writes its own answer.

    For a receiver whose Python type does not know the type of `other`: `1 + x`
    is `float`'s to answer when `x` is one, and a program's `class Money(float)`
    may write the `__radd__` that does. POOP computes the plain case itself, so
    it steps aside only where there is such a method.
    """
    return written_by_program(other, _ASKED[op])


def exchanged(receiver: Any, other: object, slot: str, *rest: object) -> Any:  # noqa: ANN401 — an operator's operands and answer
    """`receiver` and `other` through `__pow__` or `__divmod__`, as Python asks them.

    The left operand first and then the reflected method of the right one,
    except that a subclass of the receiver's class with a reflected method of
    its own is asked before it. `NotImplemented` when neither answers.
    """
    kind, theirs = type(receiver), type(other)
    name = f"__r{slot}__"
    first = (
        theirs is not kind and issubclass(theirs, kind) and programs_own(theirs, name)
    )
    asked = getattr(other, name, None)
    if first and asked is not None:
        answer = asked(receiver, *rest)
        if answer is not NotImplemented:
            return answer
    answer = getattr(receiver, f"__{slot}__")(other, *rest)
    if answer is NotImplemented and not first and asked is not None:
        return asked(receiver, *rest)
    return answer


def reflected(other: Any, slot: str, receiver: object) -> Any:  # noqa: ANN401 — an operator's operand and answer
    """What a program's `other` answers to its `slot`, or `NotImplemented`.

    Python's sequences have no number slots, so `xs * other` and `xs += other`
    ask the `__rmul__` or the `__radd__` of `other` before the sequence
    repeats or extends itself.
    """
    if programs_own(type(other), slot):
        return getattr(type(other), slot)(other, receiver)
    return NotImplemented


def repeated[R](receiver: object, other: object, by: Callable[[int], R]) -> R:
    """`receiver * other`: `by` the count `other` stands for, once it was asked."""
    answer = reflected(other, "__rmul__", receiver)
    if answer is not NotImplemented:
        return answer
    count = _repeat_count(other)
    return NotImplemented if count is NOT_A_COUNT else by(count)
