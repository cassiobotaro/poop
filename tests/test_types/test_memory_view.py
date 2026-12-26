import ast
from typing import Any

import pytest

from poop import Interpreter
from poop.parser import parse
from poop.transformers.byte_array import ByteArrayTransformer, _poop_bytearray_from
from poop.transformers.bytes import BytesTransformer
from poop.transformers.int import IntTransformer
from poop.transformers.memory_view import MemoryViewTransformer, _poop_memoryview_from
from poop.types.boolean import false, true
from poop.types.byte_array import ByteArray
from poop.types.bytes import Bytes
from poop.types.int import Int
from poop.types.list import List
from poop.types.map import Map
from poop.types.memory_view import MemoryView
from poop.types.slice import Slice
from poop.types.string import Str


def _mv(data: bytes) -> MemoryView:
    return MemoryView(memoryview(data))


def test_len() -> None:
    assert _mv(b"hello").len() == Int(5)


def test_empty_len() -> None:
    assert _mv(b"").len() == Int(0)


def test_dunder_len() -> None:
    assert len(_mv(b"abc")) == 3


def test_at_returns_byte_as_int() -> None:
    mv = _mv(b"ABC")
    assert mv.at(Int(0)) == Int(65)
    assert mv.at(Int(1)) == Int(66)


def test_at_returns_byte_value() -> None:
    assert _mv(b"Z").at(Int(0)) == Int(90)


def test_do_yields_int_values() -> None:
    seen: list[Int] = []
    _mv(b"\x01\x02\x03").do(lambda b: seen.append(b))
    assert seen == [Int(1), Int(2), Int(3)]


def test_map_returns_lazy_map() -> None:
    result = _mv(b"\x01\x02").map(lambda b: b)
    assert isinstance(result, Map)


def test_map_transforms() -> None:
    result = List(*_mv(b"\x01\x02").map(lambda b: Int(b._value * 10)))
    assert result.at(Int(0)) == Int(10)
    assert result.at(Int(1)) == Int(20)


def test_iter_yields_int_values() -> None:
    items = list(_mv(b"\x0a\x0b"))
    assert items == [Int(10), Int(11)]


def test_tobytes() -> None:
    assert _mv(b"hi").tobytes() == Bytes(b"hi")


def test_tobytes_with_order() -> None:
    assert _mv(b"hi").tobytes(Str("C")) == Bytes(b"hi")


def test_eq_equal() -> None:
    assert _mv(b"abc") == _mv(b"abc")


def test_eq_different() -> None:
    assert (_mv(b"abc") == _mv(b"xyz")) is false


def test_ne_different() -> None:
    assert (_mv(b"abc") != _mv(b"xyz")) is true


def test_str_summarizes_instead_of_printing_the_address() -> None:
    # CPython prints `<memory at 0x7f...>` — the raw pointer `Object.__hash__`
    # refuses to answer, under a class name POOP does not use, and unstable
    # enough that no test could pin it.
    assert str(_mv(b"hi")) == "<memoryview of 2 bytes>"
    assert str(_mv(b"")) == "<memoryview of 0 bytes>"


def test_repr_equals_str() -> None:
    mv = _mv(b"test")
    assert repr(mv) == str(mv)


def test_transformer_from_bytes() -> None:
    tree = parse('mv = memoryview(b"abc")')
    tree = BytesTransformer().transform(tree)
    tree = MemoryViewTransformer().transform(tree)
    ns: dict[str, object] = {
        "_poop_bytes": Bytes,
        "_poop_memoryview_from": _poop_memoryview_from,
    }
    exec(compile(tree, "<test>", "exec"), ns)  # noqa: S102
    result = ns["mv"]
    assert isinstance(result, MemoryView)
    assert result.len() == Int(3)


def test_transformer_from_bytearray() -> None:
    tree = parse("mv = memoryview(bytearray(3))")
    tree = IntTransformer().transform(tree)
    tree = ByteArrayTransformer().transform(tree)
    tree = MemoryViewTransformer().transform(tree)
    ns: dict[str, object] = {
        "_poop_int": Int,
        "_poop_bytearray_from": _poop_bytearray_from,
        "_poop_memoryview_from": _poop_memoryview_from,
    }
    exec(compile(tree, "<test>", "exec"), ns)  # noqa: S102
    result = ns["mv"]
    assert isinstance(result, MemoryView)
    assert result.len() == Int(3)


def test_factory_from_bytes_object() -> None:
    mv = _poop_memoryview_from(Bytes(b"hello"))
    assert isinstance(mv, MemoryView)
    assert mv.len() == Int(5)


def test_factory_from_bytearray_object() -> None:
    mv = _poop_memoryview_from(ByteArray(bytearray(b"hi")))
    assert isinstance(mv, MemoryView)
    assert mv.len() == Int(2)


def test_factory_from_unsupported_type_raises() -> None:
    with pytest.raises(TypeError, match="bytes-like object is required"):
        _poop_memoryview_from(Int(5))


def test_eq_with_bytes_compares_by_value() -> None:
    # CPython: memoryview(b"abc") == b"abc" is True.
    assert _mv(b"abc") == Bytes(b"abc")
    assert (_mv(b"abc") == Bytes(b"xyz")) is false


def test_eq_with_bytearray_compares_by_value() -> None:
    assert _mv(b"abc") == ByteArray(bytearray(b"abc"))


def test_hash_matches_equal_bytes() -> None:
    # eq/hash invariant: equal-by-value across the "bytes" group must hash equal.
    assert hash(_mv(b"abc")) == hash(Bytes(b"abc"))


def test_eq_with_non_memory_view_returns_false() -> None:
    assert _mv(b"abc").__eq__(Int(1)) is false


def test_ne_with_non_memory_view_returns_true() -> None:
    assert _mv(b"abc").__ne__(Int(1)) is true


def test_bare_memoryview_name_is_rewritten() -> None:
    tree = MemoryViewTransformer().transform(ast.parse("f = memoryview"))
    assign = tree.body[0]
    assert isinstance(assign, ast.Assign)
    assert isinstance(assign.value, ast.Name)
    assert assign.value.id == "_poop_memoryview_cls"


def test_at_accepts_a_boolean_index() -> None:
    assert MemoryView(memoryview(b"ab")).at(true) == Int(98)


def test_reversed_answers_a_memory_view() -> None:
    # CPython reverses a memoryview too; every receiver answers its own kind.
    reversed_view = MemoryView(memoryview(b"abc")).reversed()
    assert isinstance(reversed_view, MemoryView)
    assert reversed_view.tobytes() == Bytes(b"cba")


def test_hex_shows_the_contents() -> None:
    # With `__str__` summarizing, this is the message that shows the bytes.
    assert _mv(b"abc").hex() == Str("616263")


def test_hex_with_separator_and_bytes_per_sep() -> None:
    assert _mv(b"abcd").hex(Str("-")) == Str("61-62-63-64")
    assert _mv(b"abcd").hex(Str("-"), Int(2)) == Str("6162-6364")


def test_slice_answers_a_memory_view() -> None:
    # `mv[0:2]` is a memoryview in CPython, and `no_subscript` names `.slice`.
    sliced = _mv(b"abcd").slice(Int(0), Int(2))
    assert isinstance(sliced, MemoryView)
    assert sliced.tobytes() == Bytes(b"ab")


def test_slice_accepts_a_slice_value_object() -> None:
    assert _mv(b"abcd").slice(Slice(Int(1), Int(3))).tobytes() == Bytes(b"bc")


def test_includes_a_byte() -> None:
    # `98 in memoryview(b"ab")` is True in CPython, and `no_in` names
    # `col.includes(x)`.
    assert _mv(b"ab").includes(Int(98)) is true
    assert _mv(b"ab").includes(Int(120)) is false


def test_contains_dunder() -> None:
    assert Int(98) in _mv(b"ab")
    assert Str("b") not in _mv(b"ab")


def test_includes_with_a_foreign_argument_is_faithful() -> None:
    # CPython compares element by element, so `[1] in memoryview(b"ab")` is
    # False rather than a TypeError — and the unwrap must not turn a `List`
    # into its `_items` on the way in.
    assert _mv(b"ab").includes(List(Int(1))) is false  # ty: ignore[invalid-argument-type]


def test_index_answers_where_includes_says_yes() -> None:
    # The receiver could be told an element is there and not asked where —
    # the one sequence in the family that answered `includes` and not `index`.
    assert _mv(b"aba").includes(Int(98)) is true
    assert _mv(b"aba").index(Int(98)) == Int(1)
    assert _mv(b"aba").index(Int(97)) == Int(0)


def test_index_takes_the_start_and_stop_bounds() -> None:
    assert _mv(b"aba").index(Int(97), Int(1)) == Int(2)


def test_index_refuses_a_missing_element_in_poops_wording() -> None:
    # CPython says `memoryview.index(x): x not found` — the message written as
    # a call, with a placeholder where the value the reader passed belongs.
    with pytest.raises(ValueError, match=r"memoryview has no element equal to 99"):
        _mv(b"aba").index(Int(99))


def test_index_refuses_an_element_outside_the_bounds() -> None:
    with pytest.raises(ValueError, match=r"memoryview has no element equal to 97"):
        _mv(b"aba").index(Int(97), Int(1), Int(2))


def test_count_counts_occurrences() -> None:
    assert _mv(b"aba").count(Int(97)) == Int(2)
    assert _mv(b"aba").count(Int(98)) == Int(1)
    assert _mv(b"aba").count(Int(99)) == Int(0)


def test_count_with_a_foreign_argument_is_faithful() -> None:
    # As `includes` is: CPython compares element by element and answers 0
    # rather than refusing.
    assert _mv(b"ab").count(List(Int(1))) == Int(0)  # ty: ignore[invalid-argument-type]


def test_hex_guards_its_separator_like_bytes_does() -> None:
    wrong: Any = Int(5)
    with pytest.raises(
        TypeError, match="^#hex expects a one-character separator, got an int$"
    ):
        MemoryView(memoryview(b"ab")).hex(wrong)
    assert MemoryView(memoryview(b"ab")).hex(Str(":")) == Str("61:62")


def test_tobytes_guards_its_order() -> None:
    wrong: Any = Int(5)
    # CPython answered `tobytes() argument 'order' must be str or None, not int`.
    with pytest.raises(TypeError, match="^#tobytes expects a str, got an int$"):
        MemoryView(memoryview(b"ab")).tobytes(wrong)
    assert MemoryView(memoryview(b"ab")).tobytes(Str("C")) == Bytes(b"ab")


# --- tolist and readonly: the two memoryview names with content that the
# surface diff left after the buffer-protocol attributes were declined. Each
# scenario in openspec/specs/memoryview-type/spec.md is pinned here.


def _run(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source + "\n")
    return capsys.readouterr().out.rstrip("\n")


def test_tolist_answers_a_list_of_ints(capsys: pytest.CaptureFixture[str]) -> None:
    answer = _mv(b"ab").tolist()
    assert answer == List(Int(97), Int(98))
    assert str(answer) == "[97, 98]"
    assert answer.class_name() == Str("list")
    # A `List` prints its elements joined by a space.
    assert _run('memoryview(b"ab").tolist().print()', capsys) == "97 98"


def test_tolist_over_a_bytearray() -> None:
    answer = MemoryView(memoryview(bytearray(b"hi"))).tolist()
    assert str(answer) == "[104, 105]"


def test_tolist_of_a_slice_lists_only_its_own_bytes() -> None:
    assert str(_mv(b"abc").slice(Int(1)).tolist()) == "[98, 99]"


def test_tolist_of_an_empty_view() -> None:
    answer = _mv(b"").tolist()
    assert str(answer) == "[]"
    assert answer.len() == Int(0)


def test_readonly_is_true_over_bytes(capsys: pytest.CaptureFixture[str]) -> None:
    assert _mv(b"ab").readonly is true
    assert _run('memoryview(b"ab").readonly.print()', capsys) == "True"


def test_readonly_is_false_over_a_bytearray(capsys: pytest.CaptureFixture[str]) -> None:
    assert MemoryView(memoryview(bytearray(b"ab"))).readonly is false
    assert _run('memoryview(bytearray(b"ab")).readonly.print()', capsys) == "False"


def test_readonly_of_a_slice_follows_the_view_it_came_from() -> None:
    assert MemoryView(memoryview(bytearray(b"abc"))).slice(Int(1)).readonly is false
    assert _mv(b"abc").slice(Int(1)).readonly is true


def test_readonly_is_an_attribute(capsys: pytest.CaptureFixture[str]) -> None:
    # An attribute in CPython and here, as `real` and `Range.start` are.
    assert _run('memoryview(b"ab").readonly.print()', capsys) == "True"


# A `Boolean` needle folds to its int, as `Range`'s searches fold it: a
# memoryview holds raw ints too, and `includes(True)` answered `False` on
# `b"\x01"` where `bytes`, `bytearray` and every sibling answer `True`.


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('memoryview(b"\\x01").includes(True).print()', "True"),
        ('memoryview(b"\\x01\\x01").count(True).print()', "2"),
        ('memoryview(b"\\x00\\x01").index(True).print()', "1"),
        ('memoryview(b"\\x01").includes(False).print()', "False"),
    ],
    ids=["includes", "count", "index", "absent"],
)
def test_a_boolean_needle_is_found(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(source)
    assert capsys.readouterr().out.strip() == expected


def test_at_put_writes_through_to_the_bytearray() -> None:
    data = ByteArray(bytearray(b"abc"))
    view = MemoryView(memoryview(data._value))
    assert view.at_put(Int(-1), Int(122)) is view
    assert data == ByteArray(bytearray(b"abz"))


@pytest.mark.parametrize(
    ("data", "index", "byte", "refusal"),
    [
        (b"abc", 0, 1, "cannot be written through"),
        (bytearray(b"abc"), 9, 1, "memoryview has no element at 9"),
        (bytearray(b"abc"), 0, 256, r"^byte must be in range\(0, 256\)$"),
    ],
)
def test_at_put_refuses_what_a_view_cannot_hold(
    data: bytes | bytearray, index: int, byte: int, refusal: str
) -> None:
    with pytest.raises((IndexError, TypeError, ValueError), match=refusal):
        MemoryView(memoryview(data)).at_put(Int(index), Int(byte))
