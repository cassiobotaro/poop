"""A block's `StopIteration` is not the end of the collection.

`do`, `all`, `any` and `find` send a block to each element. A native consumer
between the block and the caller (`map`, a generator expression) reads the
block's `StopIteration` as the collection running out: `do` stops in silence,
`all` answers `True`, `any` answers `False`. The usual cause is `it.next()` on
an iterator that has run dry, so the receivers are swept rather than sampled —
the four messages are defined once, and every collection, iterator and lazy
view inherits them (`doc/adr/0082-a-block-s-stopiteration-leaves-an-eager-message-as-itself.md`).
"""

from typing import TYPE_CHECKING, Any

import pytest

from poop.errors import PoopError
from poop.interpreter import Interpreter
from poop.types import mirrors
from poop.types.boolean import false, true
from poop.types.bytes import Bytes
from poop.types.dict import Dict
from poop.types.int import Int
from poop.types.list import List
from poop.types.range import Range
from poop.types.set import Set
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.object import Object

_EXHAUSTED = "list_iterator is exhausted — send #next with a default, or ask #has_next"


def _a_dict() -> Dict:
    d = Dict()
    d.at_put(Str("a"), Int(1))
    d.at_put(Str("b"), Int(2))
    return d


# Factories, not instances: an iterator and a lazy view are one-shot, and each
# case of the sweep needs a receiver nothing has walked yet.
_RECEIVERS: dict[str, Callable[[], Any]] = {
    "list": lambda: List(Int(1), Int(2)),
    "tuple": lambda: Tuple(Int(1), Int(2)),
    "str": lambda: Str("ab"),
    "bytes": lambda: Bytes(b"ab"),
    "set": lambda: Set(Int(1), Int(2)),
    "dict": _a_dict,
    "range": lambda: Range(Int(0), Int(2)),
    "list_iterator": lambda: List(Int(1), Int(2)).iter(),
    "map": lambda: List(Int(1), Int(2)).map(lambda v: v),
}

# `Str` and `Bytes` answer `find` with CPython's substring search, which takes
# no block.
_BLOCK_FIND_RECEIVERS = [kind for kind in _RECEIVERS if kind not in {"str", "bytes"}]


def _stop(_item: object) -> None:
    raise mirrors.StopIteration("stop")


@pytest.mark.parametrize("message", ["do", "all", "any"])
@pytest.mark.parametrize("kind", list(_RECEIVERS))
def test_a_blocks_stop_iteration_leaves_the_message(kind: str, message: str) -> None:
    receiver = _RECEIVERS[kind]()
    with pytest.raises(StopIteration, match=r"^stop$"):
        getattr(receiver, message)(_stop)


@pytest.mark.parametrize("kind", _BLOCK_FIND_RECEIVERS)
def test_a_blocks_stop_iteration_leaves_find(kind: str) -> None:
    receiver = _RECEIVERS[kind]()
    with pytest.raises(StopIteration, match=r"^stop$"):
        receiver.find(_stop)


@pytest.mark.parametrize("message", ["do", "all", "any", "find"])
def test_a_dry_iterator_keeps_its_own_sentence(message: str) -> None:
    # The sentence names the iterator and both remedies; `find` used to bury
    # it under `generator raised StopIteration`.
    dry = List().iter()
    xs = List(Int(1), Int(2))
    with pytest.raises(StopIteration, match=f"^{_EXHAUSTED}$"):
        getattr(xs, message)(lambda v: dry.next())


def test_the_elements_before_the_failing_one_were_visited() -> None:
    seen: list[Object] = []

    def visit(item: Object) -> None:
        if item == Int(2):
            raise mirrors.StopIteration("at two")
        seen.append(item)

    with pytest.raises(StopIteration, match=r"^at two$"):
        List(Int(1), Int(2), Int(3)).do(visit)
    assert seen == [Int(1)]


def test_do_does_not_carry_on_past_a_dry_iterator(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = 'e = [].iter()\n[1, 2, 3].do(lambda x: e.next())\n"after".print()\n'
    with pytest.raises(PoopError, match=f"^StopIteration: {_EXHAUSTED}"):
        Interpreter().run_source(source)
    assert capsys.readouterr().out == ""


def test_a_try_catches_it(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "e = [].iter()\n"
        "Try(lambda: [1, 2].do(lambda x: e.next()))"
        ".except_(StopIteration, lambda err: err.message().print()).run()\n"
    )
    Interpreter().run_source(source)
    assert capsys.readouterr().out == f"{_EXHAUSTED}\n"


def test_a_views_own_refusal_passes_through_do_unreworded() -> None:
    # The view's block ran dry, not `do`'s: the view's `RuntimeError` is
    # POOP's own, and `do` rewords only a native one.
    dry = List().iter()
    view = List(Int(1), Int(2)).map(lambda v: dry.next())
    with pytest.raises(
        RuntimeError,
        match=r"^a block ran off the end of an iterator — ask #has_next before #next$",
    ):
        view.do(lambda v: v)


def test_all_reads_an_answer_by_its_truth() -> None:
    assert List(Int(1), Str("a")).all(lambda v: v) is true
    assert List(Int(1), Int(0)).all(lambda v: v) is false


def test_any_reads_an_answer_by_its_truth() -> None:
    assert List(Int(0), Str("a")).any(lambda v: v) is true
    assert List(Int(0), Str("")).any(lambda v: v) is false


# --- a collection changed while a message walks it ---
#
# `do` reworded CPython's `dictionary changed size during iteration`; the
# other messages that walk the same elements answered it as CPython wrote it.

_CHANGED = (
    "changed while it was being iterated — "
    "finish the iteration before adding or removing elements"
)


def _failure(source: str) -> str:
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source + "\n")
    return info.value.message


@pytest.mark.parametrize(
    "send",
    [
        "d.all(lambda k: [d.at_put(k + 10, 0), True].at(1))",
        "d.any(lambda k: [d.at_put(k + 10, 0), False].at(1))",
        "d.find(lambda k: [d.at_put(k + 10, 0), False].at(1))",
        "d.reduce(0, lambda a, k: d.at_put(k + 10, 0))",
        "d.min(key=lambda k: [d.at_put(k + 10, 0), k].at(1))",
        "d.max(key=lambda k: [d.at_put(k + 10, 0), k].at(1))",
    ],
)
def test_a_dict_changed_during_a_walk_is_refused_as_do_refuses_it(send: str) -> None:
    assert _failure(f"d = {{1: 2, 2: 3}}\n{send}") == f"RuntimeError: dict {_CHANGED}"


def test_a_set_changed_during_a_walk_is_named_as_a_set() -> None:
    source = "s = {1, 2}\ns.reduce(0, lambda a, k: s.add(k + 10))"
    assert _failure(source) == f"RuntimeError: set {_CHANGED}"


def test_a_view_changed_during_a_walk_is_named_as_do_names_it() -> None:
    source = (
        "d = {1: 2, 2: 3}\nd.keys().all(lambda k: [d.at_put(k + 10, 0), True].at(1))"
    )
    assert _failure(source) == f"RuntimeError: dict_keys {_CHANGED}"


@pytest.mark.parametrize("message", ["all", "any", "find"])
def test_a_runtime_error_the_block_raised_is_not_reworded(message: str) -> None:
    source = f'[1, 2].{message}(lambda x: RuntimeError.raise_("mine"))'
    assert _failure(source) == "RuntimeError: mine"


_DEEP = """class Deep(Object):
    def down(self, n):
        return (n == 0).if_true_if_false(lambda: 0, lambda: self.down(n - 1) + 1)


"""


@pytest.mark.parametrize("message", ["do", "all", "any", "find", "reduce"])
def test_a_recursion_too_deep_in_the_block_is_not_a_change(message: str) -> None:
    block = (
        "lambda a, x: Deep().down(100000)"
        if message == "reduce"
        else ("lambda x: Deep().down(100000)")
    )
    send = (
        f"[1].reduce(0, {block})" if message == "reduce" else f"[1].{message}({block})"
    )
    failure = _failure(_DEEP + send)
    assert failure.startswith("RecursionError")
    assert _CHANGED not in failure


def test_a_change_to_another_dict_in_the_block_names_that_dict() -> None:
    source = (
        "d = {1: 2}\n[1, 2].do(lambda x: d.keys().do(lambda k: d.at_put(k + 10, 0)))"
    )
    assert _failure(source) == f"RuntimeError: dict_keys {_CHANGED}"
