import copy
import re

import pytest

from poop.errors import ExecutionError
from poop.interpreter import Interpreter
from poop.types import mirrors
from poop.types._selectors import (
    CROSS_LANGUAGE_HINTS,
    SMALLTALK_SELECTORS,
    explain,
    receiver_label,
)
from poop.types.block import Block
from poop.types.boolean import false, true
from poop.types.dict import Dict
from poop.types.error import Error
from poop.types.float import Float
from poop.types.frozen_dict import FrozenDict
from poop.types.frozen_set import FrozenSet
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import MessageNotUnderstood, Object
from poop.types.string import Str
from poop.types.tuple import Tuple


def test_unknown_message_speaks_smalltalk_not_python() -> None:
    # `'int' object has no attribute` says attribute, not message, in a
    # language whose thesis is that everything is a message.
    with pytest.raises(
        MessageNotUnderstood, match=re.escape("does not understand #frobnicate")
    ):
        Int(5).frobnicate()


def test_unknown_message_points_at_methods_when_it_has_no_hint() -> None:
    with pytest.raises(MessageNotUnderstood, match=":methods"):
        Int(5).frobnicate()


def test_unknown_message_suggests_a_close_match() -> None:
    assert "did you mean #upper?" in explain(Str("x"), "uppercase")


def test_unknown_message_does_not_invent_a_match_for_a_meaningless_name() -> None:
    # difflib's default cutoff answers `from_bytes` here, which is worse than
    # silence: it names a message the user never meant.
    assert "did you mean" not in explain(Int(5), "frobnicate")
    assert "did you mean" not in explain(List(Int(1)), "blerg")


def test_smalltalk_selector_maps_to_the_poop_message() -> None:
    # difflib cannot reach this one — `size` and `len` share no letters.
    assert "Smalltalk's #size is #len here" in explain(List(Int(1)), "size")


def test_smalltalk_selector_table_only_maps_to_messages_that_exist() -> None:
    # A table pointing at a message POOP does not have would be worse than no
    # table: it would teach a name that fails on the next line. A spelling
    # row names the message it relies on, or `None` when it relies on none.
    probes: list[object] = [
        List(Int(1)),
        Int(1),
        Str("a"),
        true,
        none,
        Dict(),
        Block(lambda: none),
        mirrors.ValueError,
        Error(ValueError("boom")),
    ]
    for selector, row in SMALLTALK_SELECTORS.items():
        needs = row if isinstance(row, str) else row[1]
        assert needs is None or any(hasattr(p, needs) for p in probes), (
            f"#{selector} relies on #{needs}, which no POOP type answers"
        )


@pytest.mark.parametrize(
    ("receiver", "name", "hint"),
    [
        (List(Int(1)), "first", "Smalltalk's #first is .at(0) here"),
        (List(Int(1)), "last", "Smalltalk's #last is .at(-1) here"),
        (List(Int(1)), "isEmpty", "Smalltalk's #isEmpty is #len here"),
        (List(Int(1)), "add", "Smalltalk's #add is #append here"),
        (List(Int(1)), "removeFirst", "Smalltalk's #removeFirst is .pop(0) here"),
        (List(Int(1)), "asSet", "Smalltalk's #asSet is set(...) here"),
        (
            List(Int(1)),
            "detectIfNone",
            "Smalltalk's #detectIfNone is .find(lambda item: …, default=…) here",
        ),
        (
            Int(3),
            "timesRepeat",
            "Smalltalk's #timesRepeat is range(n).do(lambda item: …) here",
        ),
        (Int(3), "toDo", "Smalltalk's #toDo is range(a, b).do(lambda item: …) here"),
        (Dict(), "atIfAbsent", "Smalltalk's #atIfAbsent is #get here"),
        (
            Dict(),
            "keysAndValuesDo",
            "Smalltalk's #keysAndValuesDo is .items().do(lambda key, value: …) here",
        ),
        (
            none,
            "ifNilIfNotNil",
            "Smalltalk's #ifNilIfNotNil is #if_none_if_not_none here",
        ),
    ],
    ids=lambda a: a if isinstance(a, str) and not a.startswith("Smalltalk") else None,
)
def test_a_collection_selector_names_its_twin(
    receiver: object, name: str, hint: str
) -> None:
    assert explain(receiver, name) == (
        f"{type(receiver).__name__} does not understand #{name} — {hint}"
    )


class _Point(Object):
    """A program's class, for the selectors a class is sent."""


# One entry per row of the table beyond the collection selectors above, each
# with a receiver the row is meant for.
_BY_PROTOCOL: list[tuple[object, str, str]] = [
    (List(Int(1)), "reject", "Smalltalk's #reject is #filter_false here"),
    (List(Int(1)), "injectInto", "Smalltalk's #injectInto is #reduce here"),
    (Str("ab"), "copyFromTo", "Smalltalk's #copyFromTo is #slice here"),
    (List(Int(1)), "indexOf", "Smalltalk's #indexOf is #index here"),
    (List(Int(1)), "occurrencesOf", "Smalltalk's #occurrencesOf is #count here"),
    (List(Int(1)), "addLast", "Smalltalk's #addLast is #append here"),
    (List(Int(1)), "addFirst", "Smalltalk's #addFirst is .insert(0, item) here"),
    (List(Int(1)), "second", "Smalltalk's #second is .at(1) here"),
    (List(Int(1)), "allButFirst", "Smalltalk's #allButFirst is .slice(1) here"),
    (List(Int(1)), "allButLast", "Smalltalk's #allButLast is .slice(0, -1) here"),
    (
        List(Int(1)),
        "doWithIndex",
        "Smalltalk's #doWithIndex is .enumerate().do(lambda index, item: …) here",
    ),
    (
        List(Int(1)),
        "withIndexDo",
        "Smalltalk's #withIndexDo is .enumerate().do(lambda index, item: …) here",
    ),
    (
        List(Int(1)),
        "reverseDo",
        "Smalltalk's #reverseDo is .reversed().do(lambda item: …) here",
    ),
    (
        List(Int(1)),
        "withDo",
        "Smalltalk's #withDo is .zip(other).do(lambda a, b: …) here",
    ),
    (
        List(Int(1)),
        "withCollect",
        "Smalltalk's #withCollect is .zip(other).map(lambda a, b: …) here",
    ),
    (
        List(Int(1)),
        "detectMax",
        "Smalltalk's #detectMax is .max(key=lambda item: …) here",
    ),
    (
        List(Int(1)),
        "detectMin",
        "Smalltalk's #detectMin is .min(key=lambda item: …) here",
    ),
    (
        List(Int(1)),
        "asOrderedCollection",
        "Smalltalk's #asOrderedCollection is list(...) here",
    ),
    (Dict(), "includesKey", "Smalltalk's #includesKey is #includes here"),
    (Dict(), "associations", "Smalltalk's #associations is #items here"),
    (Dict(), "keysDo", "Smalltalk's #keysDo is .keys().do(lambda item: …) here"),
    (Dict(), "valuesDo", "Smalltalk's #valuesDo is .values().do(lambda item: …) here"),
    (List(Int(1)), "asDictionary", "Smalltalk's #asDictionary is dict(...) here"),
    (Str("ab"), "asUppercase", "Smalltalk's #asUppercase is #upper here"),
    (Str("ab"), "asLowercase", "Smalltalk's #asLowercase is #lower here"),
    (Str("ab"), "trimSeparators", "Smalltalk's #trimSeparators is #strip here"),
    (Str("ab"), "beginsWith", "Smalltalk's #beginsWith is #startswith here"),
    (Str("ab"), "startsWith", "Smalltalk's #startsWith is #startswith here"),
    (Str("ab"), "endsWith", "Smalltalk's #endsWith is #endswith here"),
    (
        Str("ab"),
        "includesSubstring",
        "Smalltalk's #includesSubstring is #includes here",
    ),
    (Str("ab"), "substrings", "Smalltalk's #substrings is #split here"),
    (Str("ab"), "lines", "Smalltalk's #lines is #splitlines here"),
    (Str("ab"), "isLetter", "Smalltalk's #isLetter is #isalpha here"),
    (Str("ab"), "isDigit", "Smalltalk's #isDigit is #isdigit here"),
    (Str("ab"), "isUppercase", "Smalltalk's #isUppercase is #isupper here"),
    (Str("ab"), "isLowercase", "Smalltalk's #isLowercase is #islower here"),
    (
        Str("ab"),
        "copyReplaceAllWith",
        "Smalltalk's #copyReplaceAllWith is #replace here",
    ),
    (Str("ab"), "asciiValue", "Smalltalk's #asciiValue is #ord here"),
    (Int(3), "asString", "Smalltalk's #asString is str(...) here"),
    (Int(3), "displayString", "Smalltalk's #displayString is str(...) here"),
    (Str("ab"), "asInteger", "Smalltalk's #asInteger is int(...) here"),
    (Int(3), "asFloat", "Smalltalk's #asFloat is float(...) here"),
    # A row is for the receivers that answer its message: an int has no
    # `upper`, and is told nothing about one.
    (Int(3), "asUppercase", "try :methods to list its messages"),
    (Float(2.5), "rounded", "Smalltalk's #rounded is #round here"),
    (Float(2.5), "truncated", "Smalltalk's #truncated is #trunc here"),
    (Float(2.5), "ceiling", "Smalltalk's #ceiling is #ceil here"),
    (Int(3), "asCharacter", "Smalltalk's #asCharacter is #chr here"),
    (Int(3), "betweenAnd", "Smalltalk's #betweenAnd is a <= x <= b here"),
    (Int(3), "to", "Smalltalk's #to is range(a, b) here"),
    (
        Int(3),
        "toByDo",
        "Smalltalk's #toByDo is range(a, b, step).do(lambda item: …) here",
    ),
    (Int(3), "respondsTo", "Smalltalk's #respondsTo is #has_attr here"),
    (Int(3), "printString", "Smalltalk's #printString is #repr here"),
    (Int(3), "perform", "Smalltalk's #perform is #get_attr here"),
    (Int(3), "isKindOf", "Smalltalk's #isKindOf is #is_instance here"),
    (_Point, "new", "Smalltalk's #new is Foo(…) here"),
    (_Point, "subclass", "Smalltalk's #subclass is class Foo(Parent): … here"),
    (Block(lambda: Int(1)), "value", "Smalltalk's #value is block(…) here"),
    (Block(lambda: Int(1)), "valueValue", "Smalltalk's #valueValue is block(…) here"),
    (
        Block(lambda: Int(1)),
        "onDo",
        "Smalltalk's #onDo is Try(block).except_(ExcType, lambda e: …).run() here",
    ),
    (
        Block(lambda: Int(1)),
        "ensure",
        "Smalltalk's #ensure is Try(block).finally_(lambda: …) here",
    ),
    (mirrors.ValueError, "signal", "Smalltalk's #signal is #raise_ here"),
    (
        Error(ValueError("boom")),
        "messageText",
        "Smalltalk's #messageText is #message here",
    ),
    # A block's selectors are answered to a block only: what is no block
    # reads as it did before the rows existed.
    (Int(3), "value", "try :methods to list its messages"),
    (Dict(), "value", "did you mean #values?"),
    # In snake case it is the POOP message, but too far from it in letters
    # for the close match to find.
    (true, "ifFalseIfTrue", "Smalltalk's #ifFalseIfTrue is #if_false_if_true here"),
]


def _sent(receiver: object, name: str) -> str:
    """What `receiver` answers when it is sent `name` and refuses it."""
    with pytest.raises(MessageNotUnderstood) as info:
        getattr(receiver, name)
    return str(info.value)


@pytest.mark.parametrize(
    ("receiver", "name", "hint"),
    _BY_PROTOCOL,
    ids=[f"{receiver_label(receiver)}.{name}" for receiver, name, _ in _BY_PROTOCOL],
)
def test_a_smalltalk_selector_names_its_twin(
    receiver: object, name: str, hint: str
) -> None:
    assert _sent(receiver, name).partition(" — ")[2] == hint


def test_a_spelling_row_is_ignored_when_the_receiver_lacks_what_it_needs() -> None:
    # `first` is `.at(0)`, and an int has no `at` — do not promise one.
    assert "Smalltalk" not in explain(Int(5), "first")


def test_smalltalk_selector_is_ignored_when_the_receiver_lacks_the_target() -> None:
    # `size` maps to `len`, but Int has no len — do not promise one.
    assert "Smalltalk" not in explain(Int(5), "size")


# the cross-language hints (Python 3.15's `_CROSS_LANGUAGE_HINTS`)


@pytest.mark.parametrize(
    ("receiver", "name", "hint"),
    [
        (List(Int(1)), "push", "did you mean #append?"),
        (Str("a"), "toUpperCase", "did you mean #upper?"),
        (Dict(), "keySet", "did you mean #keys?"),
        # CPython says `Use d[k] = v.` and `Use 'x in list'.`; both name a
        # construct POOP forbids, so the row names the message instead.
        (Dict(), "put", "did you mean #at_put?"),
        (List(Int(1)), "contains", "did you mean #includes?"),
        # A mutable message on an immutable receiver.
        (Tuple(Int(1)), "append", "did you mean to use a list?"),
        (FrozenSet(Int(1)), "add", "did you mean to use a set?"),
    ],
    ids=[
        "push",
        "toUpperCase",
        "keySet",
        "put",
        "contains",
        "tuple_append",
        "frozenset_add",
    ],
)
def test_a_name_from_another_language_names_the_poop_message(
    receiver: object, name: str, hint: str
) -> None:
    assert explain(receiver, name) == (
        f"{type(receiver).__name__} does not understand #{name} — {hint}"
    )


def test_the_foreign_rows_are_keyed_by_receiver() -> None:
    # `push` is a list word; a str has no row for it and falls through to
    # the ordinary hint.
    assert "append" not in explain(Str("a"), "push")


def test_the_foreign_rows_reach_a_subclass() -> None:
    # CPython matches with `isinstance`, so `class Stack(list)` gets the
    # list rows; POOP walks the MRO for the same result.
    class Stack(List):
        __slots__ = ()

    assert "did you mean #append?" in explain(Stack(), "push")


def test_every_foreign_row_names_a_message_the_receiver_answers() -> None:
    # A row pointing at a message the receiver lacks would teach a name that
    # fails on the next line — the same rule the Smalltalk table is held to.
    samples: dict[str, object] = {
        "list": List(),
        "str": Str(""),
        "dict": Dict(),
        "tuple": Tuple(),
        "frozenset": FrozenSet(),
        "frozendict": FrozenDict(),
        "bool": true,
    }
    for (kind, _), hint in CROSS_LANGUAGE_HINTS.items():
        match = re.search(r"#(\w+)\?", hint)
        if match is not None:
            assert hasattr(samples[kind], match.group(1)), (
                f"{kind} lacks #{match.group(1)}"
            )


# the nested-attribute hint (Python 3.15)


class _Square(Object):
    __slots__ = ("side",)

    def __init__(self) -> None:
        self.side = Int(2)

    def area(self) -> Object:
        return self.side * self.side


class _Tile(Object):
    __slots__ = ("inner",)

    def __init__(self) -> None:
        self.inner = _Square()


def test_a_message_the_inner_object_answers_is_suggested_one_level_deep() -> None:
    assert explain(_Tile(), "area").endswith("did you mean #inner.area?")


def test_the_nested_hint_runs_nothing() -> None:
    # A property is a descriptor; reading it to look inside would run code
    # while composing a refusal. CPython skips descriptors for the same reason.
    class _Trap(Object):
        __slots__ = ()

        @property
        def inner(self) -> object:
            raise AssertionError("the hint read a property")

    assert "inner" not in explain(_Trap(), "area")


def test_message_not_understood_is_an_attribute_error() -> None:
    # hasattr and three-argument getattr swallow AttributeError and nothing
    # else; a plainer base would turn Object.has_attr into a crash.
    assert issubclass(MessageNotUnderstood, AttributeError)


def test_hasattr_still_answers_false_for_an_unknown_message() -> None:
    assert hasattr(Int(5), "frobnicate") is False
    assert Int(5).has_attr(Str("frobnicate")) is false


def test_get_attr_with_default_still_answers_the_default() -> None:
    assert Int(5).get_attr(Str("frobnicate"), "fallback") == "fallback"


def test_known_message_never_reaches_the_hook() -> None:
    assert Int(5).abs() == Int(5)
    assert Str("x").upper() == Str("X")


def test_dunder_probes_never_reach_the_hook() -> None:
    # Python probes __copy__/__getstate__ on any object; routing those to the
    # hook is the classic proxy bug.
    class _Spy(Object):
        __slots__ = ()

        def does_not_understand(self, name: Str) -> object:
            raise AssertionError(f"the hook saw dunder {name!r}")

    copy.copy(_Spy())


def test_does_not_understand_is_the_hook_a_proxy_overrides() -> None:
    # Answering a callable is also the only way to reach the arguments:
    # attribute lookup runs before the call.
    class _Logging(Object):
        __slots__ = ("_log", "_target")

        def __init__(self, target: object, log: list[str]) -> None:
            self._target = target
            self._log = log

        def does_not_understand(self, name: Str) -> object:
            def forward(*args: object) -> object:
                self._log.append(str(name))
                return getattr(self._target, str(name))(*args)

            return forward

    log: list[str] = []
    proxy = _Logging(Str("hello"), log)
    assert proxy.upper() == Str("HELLO")
    assert log == ["upper"]


def test_the_hook_receives_the_selector_as_a_str() -> None:
    # The sanctioned override is the one place a program is handed a selector,
    # and it was handed CPython's raw `str`: a hook that answered the name it
    # was asked answered `'str' object has no attribute 'print'`.
    class _Echo(Object):
        __slots__ = ()

        def does_not_understand(self, name: Str) -> object:
            return name

    assert isinstance(_Echo().foo, Str)
    assert _Echo().foo.upper() == Str("FOO")
    assert _Echo().get_x.startswith(Str("get_")) is true


# the lazy views


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "[1, 2].map(lambda x: x).len()",
            "map does not understand #len — a map is lazy; materialize it with list(...) first",
        ),
        (
            "[1, 2].filter(lambda x: x).at(0)",
            "filter does not understand #at — a filter is lazy; materialize it with list(...) first",
        ),
        (
            "[1].zip([2]).reversed()",
            "zip does not understand #reversed — a zip is lazy; materialize it with list(...) first",
        ),
        (
            "[1].enumerate().includes(1)",
            "enumerate does not understand #includes — an enumerate is lazy; "
            "materialize it with list(...) first",
        ),
    ],
    ids=["map_len", "filter_at", "zip_reversed", "enumerate_includes"],
)
def test_a_lazy_view_says_how_to_materialize(source: str, expected: str) -> None:
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(source)
    assert info.value.message == f"AttributeError: {expected}"


def test_a_lazy_view_still_answers_what_it_consumes() -> None:
    assert List(Int(2), Int(1)).map(lambda x: x).sorted() == List(Int(1), Int(2))


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "(1).toDo(3, lambda i: i)",
            "int does not understand #toDo — "
            "Smalltalk's #toDo is range(a, b).do(lambda item: …) here",
        ),
        (
            "[1].detectIfNone(1, 2)",
            "list does not understand #detectIfNone — "
            "Smalltalk's #detectIfNone is .find(lambda item: …, default=…) here",
        ),
    ],
    ids=["toDo", "detectIfNone"],
)
def test_a_smalltalk_hint_names_a_collection_element_item(
    source: str, expected: str
) -> None:
    # `item`, as every other hint names an element of a collection; these
    # said `i` for a range element and `x` for the one `find` searches.
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(source + "\n")
    assert info.value.message == f"AttributeError: {expected}"


# ADR 94 moved twelve `math` functions off the numbers. The refusal is the line
# to write instead, with the receiver as the first argument.
@pytest.mark.parametrize(
    ("receiver", "name", "spelling"),
    [
        (Int(5), "factorial", "Math.factorial(5)"),
        (Int(9), "isqrt", "Math.isqrt(9)"),
        (Int(4), "gcd", "Math.gcd(4, …)"),
        (Int(4), "lcm", "Math.lcm(4, …)"),
        (Int(5), "comb", "Math.comb(5, …)"),
        (Int(5), "perm", "Math.perm(5, …)"),
        (true, "factorial", "Math.factorial(True)"),
        (Float(2.5), "isnan", "Math.isnan(2.5)"),
        (Float(2.5), "isinf", "Math.isinf(2.5)"),
        (Float(2.5), "isfinite", "Math.isfinite(2.5)"),
        (Float(2.5), "isnormal", "Math.isnormal(2.5)"),
        (Float(2.5), "issubnormal", "Math.issubnormal(2.5)"),
        (Float(-0.0), "signbit", "Math.signbit(-0.0)"),
    ],
    ids=lambda x: x if isinstance(x, str) else receiver_label(x),
)
def test_a_message_moved_to_math_names_its_math_spelling(
    receiver: object, name: str, spelling: str
) -> None:
    label = receiver_label(receiver)
    assert _sent(receiver, name) == (
        f"{label} does not understand #{name} — it is a Math function: {spelling}"
    )


def test_a_class_receiver_is_written_as_math_s_parameter() -> None:
    assert _sent(Int, "factorial").endswith("Math.factorial(n)")
    assert _sent(Float, "isnan").endswith("Math.isnan(x)")


def test_a_float_is_not_hinted_for_an_integer_function() -> None:
    assert "Math" not in _sent(Float(2.5), "factorial")
