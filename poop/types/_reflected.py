from typing import TYPE_CHECKING, Any

from poop.types._repeat import _repeat_count
from poop.types._sentinel import NOT_A_COUNT
from poop.types._unequal import programs_own

if TYPE_CHECKING:
    from collections.abc import Callable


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
