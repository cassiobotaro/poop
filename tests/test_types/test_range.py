from typing import TYPE_CHECKING, Any

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types.boolean import Boolean, false, true
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.range import Range
from poop.types.string import Str

if TYPE_CHECKING:
    from collections.abc import Iterator


def _range(start: int, stop: int) -> Range:
    return Range(Int(start), Int(stop))


# The displayed form is the sequence's *exclusive* spelling, the one CPython
# prints and the one that reads back as the same range. `_range(1, 3)` is built
# with the inclusive bound the constructor takes internally and yields 1, 2, 3
# — so it prints as `range(1, 4)`, not as the slots it happens to hold.
def test_str() -> None:
    assert str(_range(1, 3)) == "range(1, 4)"


def test_str_with_step() -> None:
    assert str(Range(Int(1), Int(9), Int(2))) == "range(1, 10, 2)"


def test_str_descending() -> None:
    assert str(_range(5, 3)) == "range(5, 2, -1)"


def test_str_round_trips_through_the_python_spelling() -> None:
    # Printing the raw slots showed `range(0, 2)` for a range yielding 0, 1, 2:
    # a spelling that, read back, is a different sequence.
    assert str(_range(0, 2)) == str(range(3))
    assert str(Range(Int(0), Int(4), Int(2))) == str(range(0, 5, 2))


def test_repr_delegates_to_str() -> None:
    r = _range(1, 3)
    assert repr(r) == str(r)


def test_len() -> None:
    assert _range(1, 3).len() == Int(3)
    assert _range(1, 1).len() == Int(1)


def test_do_iterates_all_elements() -> None:
    results: list[int] = []
    _range(1, 3).do(lambda i: results.append(int(i)))
    assert results == [1, 2, 3]


def test_do_descending_range() -> None:
    results: list[int] = []
    _range(5, 3).do(lambda i: results.append(int(i)))
    assert results == [5, 4, 3]


def test_map_transforms_elements() -> None:
    result = _range(1, 3).map(lambda i: i + Int(10))
    assert List(*result) == List(Int(11), Int(12), Int(13))


def test_filter_keeps_matching() -> None:
    result = _range(1, 5).filter(lambda i: i % Int(2) == Int(0))
    assert List(*result) == List(Int(2), Int(4))


def test_filter_false_keeps_non_matching() -> None:
    result = _range(1, 5).filter_false(lambda i: i % Int(2) == Int(0))
    assert List(*result) == List(Int(1), Int(3), Int(5))


def test_detect_finds_first_match() -> None:
    result = _range(1, 5).find(lambda i: i > Int(3))
    assert result == Int(4)


def test_detect_returns_none_when_not_found() -> None:
    assert _range(1, 5).find(lambda i: i > Int(9)) is none


def test_do_returns_none() -> None:
    assert _range(1, 3).do(lambda i: i) is none


def test_reduce_sum() -> None:
    assert _range(1, 5).reduce(Int(0), lambda acc, i: acc + i) == Int(15)


def test_reduce_product() -> None:
    assert _range(1, 4).reduce(Int(1), lambda acc, i: acc * i) == Int(24)


def test_is_none_inherited() -> None:
    assert _range(1, 3).is_none() is false


def test_class_name() -> None:
    assert _range(1, 3).class_name() == Str("range")


def test_equal_ranges_compare_equal() -> None:
    # Two ranges with the same sequence must compare equal (mirroring
    # Python's `range`), and the result must be a POOP Boolean — not a
    # raw Python bool — so transparency holds.
    result = _range(0, 5) == _range(0, 5)
    assert isinstance(result, Boolean)
    assert result is true


def test_unequal_ranges_compare_unequal() -> None:
    assert (_range(0, 5) == _range(0, 7)) is false
    assert (_range(0, 5) != _range(0, 7)) is true


def test_ranges_with_same_sequence_but_different_encoding_are_equal() -> None:
    # Range(0, 4, 2) and Range(0, 5, 2) both yield [0, 2, 4]; POOP's
    # inclusive upper bound is an internal detail and must not leak into
    # equality.
    a = Range(Int(0), Int(4), Int(2))
    b = Range(Int(0), Int(5), Int(2))
    assert (a == b) is true


def test_range_not_equal_to_non_range() -> None:
    assert (_range(0, 5) == Int(0)) is false


def test_equal_ranges_hash_equal() -> None:
    assert hash(_range(0, 5)) == hash(_range(0, 5))
    assert {_range(0, 5): Int(1)}[_range(0, 5)] == Int(1)


def test_all_returns_true_when_all_match() -> None:
    assert _range(2, 4).all(lambda i: i > Int(1)) is true


def test_all_returns_false_when_some_dont_match() -> None:
    assert _range(1, 4).all(lambda i: i > Int(2)) is false


def test_any_returns_true_when_some_match() -> None:
    assert _range(1, 4).any(lambda i: i > Int(3)) is true


def test_any_returns_false_when_none_match() -> None:
    assert _range(1, 3).any(lambda i: i > Int(5)) is false


def test_includes_returns_true_for_element_in_range() -> None:
    assert _range(1, 5).includes(Int(3)) is true


def test_includes_returns_false_for_element_outside_range() -> None:
    assert _range(1, 5).includes(Int(6)) is false


def test_includes_non_value_argument_answers_false() -> None:
    # A non-`_value` argument (List) must reach range.__contains__ raw and
    # answer false by equality scan (as in Python's `[1] in range(1, 5)`),
    # not leak the internal `_value` name through dispatch.
    assert _range(1, 5).includes(List(Int(1))) is false


def test_at_returns_element() -> None:
    assert _range(3, 7).at(Int(0)) == Int(3)


def test_at_negative_index() -> None:
    assert _range(3, 7).at(Int(-1)) == Int(7)


def test_reversed_iterates_in_reverse() -> None:
    results: list[int] = []
    _range(1, 3).reversed().do(lambda i: results.append(int(i)))
    assert results == [3, 2, 1]


def test_reversed_len_is_same() -> None:
    assert _range(1, 5).reversed().len() == Int(5)


def test_range_with_ascending_step() -> None:
    results: list[int] = []
    Range(Int(1), Int(9), Int(2)).do(lambda i: results.append(int(i)))
    assert results == [1, 3, 5, 7, 9]


def test_range_with_descending_step() -> None:
    results: list[int] = []
    Range(Int(9), Int(1), Int(-2)).do(lambda i: results.append(int(i)))
    assert results == [9, 7, 5, 3, 1]


def test_range_with_step_len() -> None:
    assert Range(Int(1), Int(9), Int(2)).len() == Int(5)


def test_reversed_with_step() -> None:
    results: list[int] = []
    Range(Int(1), Int(9), Int(2)).reversed().do(lambda i: results.append(int(i)))
    assert results == [9, 7, 5, 3, 1]


# Regression: when stop is not on a step boundary, the forward sequence's last
# element is not stop, so seeding the reversed range from stop produced
# non-members. reversed() must mirror CPython's reversed(range(...)).
def test_reversed_with_step_off_boundary() -> None:
    results: list[int] = []
    Range(Int(0), Int(10), Int(3)).reversed().do(lambda i: results.append(int(i)))
    assert results == [9, 6, 3, 0]
    assert results == list(reversed(range(0, 11, 3)))


def test_reversed_descending_off_boundary() -> None:
    results: list[int] = []
    Range(Int(10), Int(0), Int(-3)).reversed().do(lambda i: results.append(int(i)))
    assert results == [1, 4, 7, 10]
    assert results == list(reversed(range(10, -1, -3)))


def test_reversed_single_element() -> None:
    results: list[int] = []
    Range(Int(5), Int(5), Int(1)).reversed().do(lambda i: results.append(int(i)))
    assert results == [5]


def test_reversed_empty_stays_empty() -> None:
    empty = Range(Int(5), Int(3), Int(1))
    assert empty.len() == Int(0)
    results: list[int] = []
    empty.reversed().do(lambda i: results.append(int(i)))
    assert results == []
    assert empty.reversed().len() == Int(0)


def test_start() -> None:
    assert _range(3, 7).start == Int(3)


def test_stop_answers_the_exclusive_bound_like_cpython() -> None:
    # `range(3).stop` is 3 in Python. The inclusive `_stop` slot is how a Range
    # stores a sequence, not what it answers — `Slice.stop`, handed its bound
    # rather than encoding one, already answered the exclusive form.
    assert _range(3, 7).stop == Int(8)
    assert Range(Int(0), Int(4), Int(2)).stop == Int(5)


def test_start_and_step_are_answered_from_the_slots() -> None:
    # Neither is re-encoded, so neither needs the materialized range.
    assert _range(3, 7).start == Int(3)
    assert Range(Int(0), Int(4), Int(2)).step == Int(2)


def test_step_default_ascending() -> None:
    assert _range(1, 5).step == Int(1)


def test_step_default_descending() -> None:
    assert _range(5, 1).step == Int(-1)


def test_step_explicit() -> None:
    assert Range(Int(1), Int(9), Int(2)).step == Int(2)


def test_count_present() -> None:
    assert _range(1, 5).count(Int(3)) == Int(1)


def test_count_absent() -> None:
    assert _range(1, 5).count(Int(9)) == Int(0)


def test_count_with_step_not_hit() -> None:
    assert Range(Int(1), Int(9), Int(2)).count(Int(4)) == Int(0)


def test_index_found() -> None:
    assert _range(1, 5).index(Int(3)) == Int(2)


def test_index_first_element() -> None:
    assert _range(1, 5).index(Int(1)) == Int(0)


def test_index_not_found_raises() -> None:
    # CPython answers `range.index(x): x not in range` — the sentence
    # `no_element_equal_to`'s docstring quotes as the thing it replaced, with
    # only the noun changed. Every other sequence already routed through it.
    with pytest.raises(ValueError, match="range has no element equal to 9"):
        _range(1, 5).index(Int(9))


def test_slice_with_step() -> None:
    # A Range answers a Range, as `range(0, 11)[0:5:2]` does in CPython.
    result = _range(0, 10).slice(Int(0), Int(5), Int(2))
    assert result == Range(Int(0), Int(4), Int(2))
    assert list(result) == [Int(0), Int(2), Int(4)]


def test_slice_open_ended() -> None:
    # Open-ended slice with a POOP `none` stop. POOP's Range
    # is inclusive, so range(0, 5) is [0, 1, 2, 3, 4, 5].
    result = _range(0, 5).slice(Int(2), none)
    assert result == Range(Int(2), Int(5))
    assert list(result) == [Int(2), Int(3), Int(4), Int(5)]


def test_sum_returns_total() -> None:
    assert _range(1, 4).sum() == Int(10)


def test_sum_single_element() -> None:
    assert _range(5, 5).sum() == Int(5)


def test_step_zero_raises_at_construction() -> None:
    with pytest.raises(ValueError, match="step must not be zero"):
        Range(Int(0), Int(5), Int(0))


def test_range_wrong_type_args_are_faithful_not_value_leaks() -> None:
    # A non-`_value` argument (a List) must reach the
    # underlying range method raw. `count` answers 0 by equality scan (as in
    # Python), `index` raises ValueError, `at` raises TypeError — none leak the
    # internal `#_value` name.
    bad: Any = List(Int(1), Int(2))
    assert Range(Int(0), Int(5)).count(bad)._value == 0
    with pytest.raises(ValueError) as vexc:
        Range(Int(0), Int(5)).index(bad)
    assert "_value" not in str(vexc.value)
    with pytest.raises(TypeError) as texc:
        Range(Int(0), Int(5)).at(bad)
    assert "_value" not in str(texc.value)
    assert "does not understand" not in str(texc.value)


def test_at_accepts_a_boolean_index() -> None:
    assert Range(Int(10), Int(20)).at(true) == Int(11)


def test_slice_answers_a_range_not_a_materialized_list() -> None:
    # `range(10)[1:3]` is `range(1, 3)` in CPython, and `reversed()` already
    # answered a Range. A List allocated one Int per member of the result, so
    # slicing a huge range materialized it.
    assert Range(Int(0), Int(999999999999)).slice(Int(0), Int(3)) == Range(
        Int(0), Int(2)
    )


def test_slice_with_a_negative_step_answers_a_range() -> None:
    result = Range(Int(0), Int(4)).slice(none, none, Int(-1))
    assert result == Range(Int(4), Int(0), Int(-1))
    assert list(result) == [Int(4), Int(3), Int(2), Int(1), Int(0)]


def test_an_empty_slice_answers_an_empty_range() -> None:
    result = Range(Int(0), Int(4)).slice(Int(3), Int(1))
    assert result.len() == Int(0)
    assert str(result) == "range(3, 1)"


def test_sorted_answers_a_list() -> None:
    assert _range(1, 3).sorted() == List(Int(1), Int(2), Int(3))


# A `Range` holds raw Python ints — the only receiver that does —
# so a searched `Boolean` used to cross into the native `range` intact and
# compare unequal to every element, while `at` and `__init__` folded it because
# they route through `_index`. The three searches now fold it too, so a boolean
# is 1/0 wherever the language looks for one.
def test_includes_folds_a_boolean_to_one() -> None:
    assert Range(Int(1), Int(5), Int(2)).includes(true) == true


def test_includes_folds_a_boolean_to_zero() -> None:
    assert Range(Int(0), Int(4), Int(2)).includes(false) == true
    assert Range(Int(1), Int(5), Int(2)).includes(false) == false


def test_count_folds_a_boolean() -> None:
    assert Range(Int(1), Int(5), Int(2)).count(true) == Int(1)
    assert Range(Int(1), Int(5), Int(2)).count(false) == Int(0)


def test_index_folds_a_boolean() -> None:
    assert Range(Int(1), Int(5), Int(2)).index(true) == Int(0)
    assert Range(Int(0), Int(4), Int(2)).index(false) == Int(0)


def test_a_boolean_search_agrees_with_the_int_it_folds_to() -> None:
    # The contradiction the proposal is named for: the language answers
    # `True == 1`, so a range holding 1 cannot answer that it holds no element
    # equal to True.
    rng = Range(Int(1), Int(5), Int(2))
    assert rng.includes(true) == rng.includes(Int(1))
    assert rng.count(true) == rng.count(Int(1))
    assert rng.index(true) == rng.index(Int(1))


def test_a_foreign_value_still_answers_rather_than_raising() -> None:
    # `_searched` is not `_index`: a search must answer for a value that is no
    # index at all, which is why the fold could not simply reuse the
    # constructor's helper.
    rng = Range(Int(1), Int(5), Int(2))
    assert rng.includes(Str("a")) == false
    assert rng.count(Str("a")) == Int(0)
    with pytest.raises(ValueError, match="no element equal to"):
        rng.index(Str("a"))


# Truthiness and membership: the two protocol slots every other collection
# wires. `Range` had only the `len` message, so `Object`'s default held and an
# empty range was truthy.


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("range(0).not_().print()", "True"),
        ("range(5, 2).not_().print()", "True"),
        ("range(3).not_().print()", "False"),
        ("range(0, 10, 2).includes(4).print()", "True"),
        ("range(2).includes(True).print()", "True"),
        ("range(0).includes(0).print()", "False"),
        ("range(0, 10, 2).includes(5).print()", "False"),
    ],
    ids=["empty", "empty_descending", "full", "held", "boolean", "none_held", "absent"],
)
def test_truthiness_and_membership(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(source)
    assert capsys.readouterr().out.strip() == expected


def test_assert_fails_on_an_empty_range() -> None:
    with pytest.raises(ExecutionError, match="AssertionError: empty"):
        Interpreter().run_source('range(0).assert_("empty")')


def test_len_and_contains_are_wired() -> None:
    assert len(Range(Int(0), Int(2))) == 3
    assert Int(1) in Range(Int(0), Int(2))
    assert true in Range(Int(0), Int(2))
    assert Int(7) not in Range(Int(0), Int(2))


# --- a range larger than a native length ---
#
# `len` on a native range answers a C integer and fails past `sys.maxsize`
# with `Python int too large to convert to C ssize_t`; the message `len`, the
# truth of the range and the refusal of an index past its end all went
# through it (`doc/adr/0085-a-range-counts-itself.md`).

_HUGE = 10**30


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    Interpreter().run_source(source + "\n")
    return capsys.readouterr().out.strip()


@pytest.mark.parametrize(
    ("source", "length"),
    [
        ("range(10**30)", _HUGE),
        ("range(0, 10**30, 7)", 142857142857142857142857142858),
        ("range(10**30, 0, -1)", _HUGE),
        ("range(10**30, 0, -7)", 142857142857142857142857142858),
        ("range(10**30, 10**30)", 0),
        ("range(5)", 5),
        ("range(5, 0, -2)", 3),
    ],
)
def test_a_range_answers_its_length_whatever_its_size(
    source: str, length: int, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _printed(f"{source}.len().print()", capsys) == str(length)


def test_a_huge_range_is_truthy(capsys: pytest.CaptureFixture[str]) -> None:
    source = "bool(range(10**30)).print()\nrange(10**30).not_().print()"
    assert _printed(source, capsys) == "True\nFalse"


def test_an_empty_range_is_still_falsy(capsys: pytest.CaptureFixture[str]) -> None:
    assert _printed("range(0).not_().print()", capsys) == "True"


def test_an_index_past_the_end_of_a_huge_range_is_refused_in_poops_words() -> None:
    refusal = f"range has no element at {10**31} — it has {_HUGE} elements"
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source("range(10**30).at(10**31)\n")
    assert info.value.message == f"IndexError: {refusal}"


def test_the_native_length_slot_still_fails_past_a_native_length() -> None:
    # The slot is CPython's and answers a C integer; nothing in the package
    # reads a range's length through it.
    with pytest.raises(OverflowError):
        len(Range(Int(0), Int(_HUGE - 1)))


def test_sorting_a_range_too_long_for_a_list_reads_none_of_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Read first, it would fill the memory of the machine running the suite.
    def refused(_range: Range) -> Iterator[Int]:
        yield pytest.fail("an element was read before the length was asked for")

    monkeypatch.setattr(Range, "__iter__", refused)
    with pytest.raises(OverflowError):
        Range(Int(0), Int(_HUGE - 1)).sorted()
