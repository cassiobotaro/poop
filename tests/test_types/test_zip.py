import ast
from typing import Any

import pytest

from poop.parser import parse
from poop.transformers.boolean import BooleanTransformer
from poop.transformers.int import IntTransformer
from poop.transformers.list import ListTransformer
from poop.transformers.zip import ZipTransformer, _poop_zip
from poop.types import mirrors
from poop.types.boolean import false, true
from poop.types.float import Float
from poop.types.int import Int
from poop.types.int import Int as _Int
from poop.types.list import List
from poop.types.none import none
from poop.types.range import Range
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.zip import Zip


def test_zip_two_lists() -> None:
    result = list(List(Int(1), Int(2)).zip(List(Str("a"), Str("b"))))
    assert result == [Tuple(Int(1), Str("a")), Tuple(Int(2), Str("b"))]


def test_zip_three_iterables() -> None:
    a = List(Int(1), Int(2))
    b = List(Int(3), Int(4))
    c = List(Int(5), Int(6))
    result = list(a.zip(b, c))
    assert result == [Tuple(Int(1), Int(3), Int(5)), Tuple(Int(2), Int(4), Int(6))]


def test_zip_stops_at_shortest() -> None:
    result = list(List(Int(1), Int(2), Int(3)).zip(List(Str("a"))))
    assert result == [Tuple(Int(1), Str("a"))]


def test_zip_empty() -> None:
    assert list(List().zip(List(Int(1)))) == []


def test_zip_strict_equal_lengths() -> None:
    result = list(List(Int(1), Int(2)).zip(List(Int(3), Int(4)), strict=true))
    assert result == [Tuple(Int(1), Int(3)), Tuple(Int(2), Int(4))]


def test_zip_strict_unequal_raises() -> None:
    z = List(Int(1), Int(2)).zip(List(Int(3)), strict=true)
    with pytest.raises(ValueError):
        list(z)


def test_zip_strict_shorter_names_the_collection_that_ran_out() -> None:
    # CPython: `zip() argument 2 is shorter than argument 1` — the builtin as
    # a call, and arguments numbered from the call, where the receiver is 1.
    z = List(Int(1), Int(2)).zip(List(Int(3)), strict=true)
    with pytest.raises(ValueError) as info:
        list(z)
    assert str(info.value) == (
        "zip is strict: collection 2 ran out while collection 1 still had elements"
    )


def test_zip_strict_longer_names_the_collection_that_outlasted() -> None:
    z = List(Int(1)).zip(List(Int(2), Int(3)), strict=true)
    with pytest.raises(ValueError) as info:
        list(z)
    assert str(info.value) == (
        "zip is strict: collection 2 still had elements when collection 1 ran out"
    )


def test_zip_strict_numbers_a_third_collection() -> None:
    z = List(Int(1)).zip(List(Int(2)), List(), strict=true)
    with pytest.raises(ValueError) as info:
        list(z)
    assert str(info.value) == (
        "zip is strict: collection 3 ran out while collection 1 still had elements"
    )


def test_zip_strict_over_no_collections_pairs_nothing() -> None:
    assert list(Zip(strict=true)) == []


def test_zip_returns_zip_instance() -> None:
    assert isinstance(List(Int(1)).zip(List(Int(2))), Zip)


def test_zip_is_one_shot() -> None:
    # Matches Python's zip: once exhausted, further iteration is empty.
    z = List(Int(1), Int(2)).zip(List(Str("a"), Str("b")))
    first = list(z)
    second = list(z)
    assert first == [Tuple(Int(1), Str("a")), Tuple(Int(2), Str("b"))]
    assert second == []


def test_zip_do() -> None:
    seen: list[Tuple] = []
    List(Int(1), Int(2)).zip(List(Str("a"), Str("b"))).do(lambda t: seen.append(t))
    assert seen == [Tuple(Int(1), Str("a")), Tuple(Int(2), Str("b"))]


def test_zip_map() -> None:
    result = (
        List(Int(1), Int(2)).zip(List(Int(10), Int(20))).map(lambda t: t.at(Int(0)))
    )
    assert List(*result) == List(Int(1), Int(2))


def test_zip_on_range() -> None:
    result = list(Range(Int(1), Int(3)).zip(List(Str("a"), Str("b"), Str("c"))))
    assert result == [
        Tuple(Int(1), Str("a")),
        Tuple(Int(2), Str("b")),
        Tuple(Int(3), Str("c")),
    ]


def test_zip_eq_identity() -> None:
    z = List(Int(1)).zip(List(Int(2)))
    assert (z == z) is true
    assert (z == List(Int(1)).zip(List(Int(2)))) is false


def test_zip_ne_different() -> None:
    z1 = List(Int(1)).zip(List(Int(2)))
    z2 = List(Int(1)).zip(List(Int(2)))
    assert (z1 != z2) is true


def test_zip_str() -> None:
    assert str(List(Int(1)).zip(List(Int(2)))) == "<zip>"


def test_zip_rejects_non_iterable_source() -> None:
    with pytest.raises(TypeError, match="^#zip expects a collection, got an int$"):
        Zip(Int(42), List(Int(1)))


def test_transformer_two_args() -> None:
    tree = parse("z = zip([1], [2])")
    tree = IntTransformer().transform(tree)
    tree = ListTransformer().transform(tree)
    tree = ZipTransformer().transform(tree)
    ns: dict[str, object] = {
        "_poop_zip": _poop_zip,
        "_poop_int": _Int,
        "_poop_list": List,
    }
    exec(compile(tree, "<test>", "exec"), ns)  # noqa: S102
    assert isinstance(ns["z"], Zip)


def test_transformer_three_args() -> None:
    tree = parse("z = zip([1], [2], [3])")
    tree = IntTransformer().transform(tree)
    tree = ListTransformer().transform(tree)
    tree = ZipTransformer().transform(tree)
    ns: dict[str, object] = {
        "_poop_zip": _poop_zip,
        "_poop_int": _Int,
        "_poop_list": List,
    }
    exec(compile(tree, "<test>", "exec"), ns)  # noqa: S102
    z = ns["z"]
    assert isinstance(z, Zip)
    assert list(z) == [Tuple(Int(1), Int(2), Int(3))]


def test_transformer_strict_true() -> None:
    tree = parse("z = zip([1, 2], [3, 4], strict=True)")
    tree = BooleanTransformer().transform(tree)
    tree = IntTransformer().transform(tree)
    tree = ListTransformer().transform(tree)
    tree = ZipTransformer().transform(tree)
    ns: dict[str, object] = {
        "_poop_zip": _poop_zip,
        "_poop_true": true,
        "_poop_false": false,
        "_poop_int": _Int,
        "_poop_list": List,
    }
    exec(compile(tree, "<test>", "exec"), ns)  # noqa: S102
    z = ns["z"]
    assert isinstance(z, Zip)
    result = list(z)  # type: ignore[arg-type]
    assert result == [Tuple(Int(1), Int(3)), Tuple(Int(2), Int(4))]


def test_transformer_strict_unequal_raises() -> None:
    tree = parse("z = zip([1], [2, 3], strict=True)")
    tree = BooleanTransformer().transform(tree)
    tree = IntTransformer().transform(tree)
    tree = ListTransformer().transform(tree)
    tree = ZipTransformer().transform(tree)
    ns: dict[str, object] = {
        "_poop_zip": _poop_zip,
        "_poop_true": true,
        "_poop_false": false,
        "_poop_int": _Int,
        "_poop_list": List,
    }
    exec(compile(tree, "<test>", "exec"), ns)  # noqa: S102
    z = ns["z"]
    assert isinstance(z, Zip)
    with pytest.raises(ValueError):
        list(z)


def test_iter_returns_self() -> None:
    z = List(Int(1), Int(2)).zip(List(Int(3), Int(4)))
    assert z.iter() is z


def test_next_advances() -> None:
    z = List(Int(1), Int(2)).zip(List(Int(10), Int(20)))
    assert z.next() == Tuple(Int(1), Int(10))
    assert z.next() == Tuple(Int(2), Int(20))


def test_exhaustion_raises_stop_iteration() -> None:
    z = List(Int(1)).zip(List(Int(10)))
    z.next()
    with pytest.raises(StopIteration):
        z.next()


def test_next_default_on_exhaustion() -> None:
    z = List(Int(1)).zip(List(Int(10)))
    z.next()
    fallback = Tuple(Int(-1), Int(-1))
    assert z.next(fallback) is fallback


def test_do_consumes_one_shot() -> None:
    # `.do()` iterates the Zip, consuming it; a second call yields nothing.
    z = List(Int(1), Int(2)).zip(List(Int(10), Int(20)))
    seen_a: list[Tuple] = []
    z.do(lambda t: seen_a.append(t))
    seen_b: list[Tuple] = []
    z.do(lambda t: seen_b.append(t))
    assert seen_a == [Tuple(Int(1), Int(10)), Tuple(Int(2), Int(20))]
    assert seen_b == []


@pytest.mark.parametrize("strict", [None, none, false])
def test_poop_zip_takes_an_absent_strict_as_false(strict: Any) -> None:
    assert list(_poop_zip(List(Int(1)), List(), strict=strict)) == []


def test_poop_zip_accepts_boolean_strict() -> None:
    with pytest.raises(ValueError, match="zip is strict"):
        list(_poop_zip(List(Int(1)), List(), strict=true))


def test_a_value_error_met_while_zipping_strictly_is_left_as_it_is() -> None:
    def fails(_item: object) -> Int:
        raise mirrors.ValueError("mine")

    with pytest.raises(ValueError, match="^mine$"):
        list(List(Int(1)).map(fails).zip(List(Int(2)), strict=true))


def test_poop_zip_rejects_non_boolean_strict() -> None:
    with pytest.raises(TypeError, match="strict must be bool, got float"):
        _poop_zip(List(Int(1)), List(Int(2)), strict=Float(1.0))


def test_bare_zip_name_is_rewritten() -> None:
    tree = ZipTransformer().transform(ast.parse("f = zip"))
    assign = tree.body[0]
    assert isinstance(assign, ast.Assign)
    assert isinstance(assign.value, ast.Name)
    assert assign.value.id == "_poop_zip_cls"
