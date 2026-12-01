"""Time three ways of sending a block to each of 1000 elements.

Usage: uv run python openspec/changes/block-stop-iteration/bench_walk.py

`drain` is how `do` walks before this change, `loop` is the spelling the
change adopts, and `guarded` is the alternative design.md rejects: each
element sent through the guard `Map` and `Filter` use. Each spelling is held
here, so the comparison reads the same before and after the change is applied.
"""

import sys
import timeit
from collections import deque
from typing import TYPE_CHECKING

from poop.executor import execute
from poop.interpreter import Interpreter
from poop.types._block_view import _BlockView

if TYPE_CHECKING:
    from collections.abc import Callable

_PROGRAM = "xs = list(range(1000))\nblock = lambda x: x\n"
_ELEMENTS = 1000
_CALLS = 200
_RUNS = 7


def _spellings() -> dict[str, Callable[[], None]]:
    interpreter = Interpreter()
    namespace = interpreter.new_namespace()
    execute(interpreter.transform_source(_PROGRAM), namespace=namespace)
    xs, block = namespace["xs"], namespace["block"]

    def drain() -> None:
        deque(map(block, xs._iter_items()), maxlen=0)

    def loop() -> None:
        for item in xs._iter_items():
            block(item)

    def guarded() -> None:
        call = _BlockView._call
        deque((call(block, item) for item in xs._iter_items()), maxlen=0)

    return {"drain": drain, "loop": loop, "guarded": guarded}


def main() -> None:
    for name, spelling in _spellings().items():
        best = min(timeit.repeat(spelling, number=_CALLS, repeat=_RUNS))
        per_element = best / _CALLS / _ELEMENTS * 1e9
        sys.stdout.write(f"{name:8s} {per_element:6.1f} ns per element\n")


if __name__ == "__main__":
    main()
