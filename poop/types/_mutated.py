"""The refusal for a collection changed while it was being iterated.

CPython answers `dictionary changed size during iteration`: `dictionary` is not
a word POOP uses — the receiver prints as a `dict` — and "during iteration"
describes a `for` loop the program did not write. It wrote `#do`.

Only a *native* `RuntimeError` is reworded. POOP raises its own through
`mirrors.RuntimeError` (the block-ran-off-the-end message in `Map`/`Filter`,
`Try`'s already-executed refusal), and user code can only raise the mirror too,
since `RuntimeError.raise_(...)` names it — so a native one reaching an
iteration site came from CPython.
"""

from poop.types import mirrors


def reword_if_native(exc: RuntimeError, label: str) -> Exception:
    """`exc` itself unless it is CPython's own change-mid-walk sentence.

    The test is on `type(exc)`, not `isinstance`: `PoopExcMeta` makes a mirror
    match its native twin on purpose — that is how `except_(RuntimeError, h)`
    catches a raw one — so `isinstance(exc, mirrors.RuntimeError)` is true
    of *every* RuntimeError, POOP's own messages included.
    """
    # Only CPython's sentence for a collection changed mid-walk, `dictionary
    # changed size during iteration` and its kin: a `RecursionError`, or any
    # other the walk raised, is left as raised.
    if type(exc) is not RuntimeError or "during iteration" not in str(exc):
        return exc
    return mirrors.RuntimeError(
        f"{label} changed while it was being iterated — "
        "finish the iteration before adding or removing elements"
    )


def iterating(receiver: object) -> str:
    """The label for a receiver being iterated — its own cloaked name."""
    return type(receiver).__name__
