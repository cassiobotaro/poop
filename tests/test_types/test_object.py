from typing import Any

import pytest

from poop.errors import PoopError
from poop.interpreter import Interpreter
from poop.types import mirrors
from poop.types.block import Block
from poop.types.boolean import false, true
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import MessageNotUnderstood, Object
from poop.types.string import Str


def test_is_none_returns_false() -> None:
    assert Object().is_none() is false


def test_not_none_returns_true() -> None:
    assert Object().not_none() is true


def test_is_identical_same_object() -> None:
    obj = Object()
    assert obj.is_identical(obj) is true


def test_is_identical_distinct_objects() -> None:
    assert Object().is_identical(Object()) is false


def test_is_identical_value_equal_distinct() -> None:
    assert Int(1).is_identical(Int(1)) is false


def test_not_identical_same_object() -> None:
    obj = Object()
    assert obj.not_identical(obj) is false


def test_not_identical_distinct_objects() -> None:
    assert Object().not_identical(Object()) is true


def test_not_truthy_object_returns_false() -> None:
    class Truthy(Object):
        def __bool__(self) -> bool:
            return True

    assert Truthy().not_() is false


def test_not_falsy_object_returns_true() -> None:
    class Falsy(Object):
        def __bool__(self) -> bool:
            return False

    assert Falsy().not_() is true


def test_class_name_returns_type_name() -> None:
    assert Object().class_name() == Str("object")


def test_has_attr_existing_method() -> None:
    assert Object().has_attr(Str("class_name")) is true


def test_has_attr_missing_method() -> None:
    assert Object().has_attr(Str("nonexistent")) is false


def test_is_instance_returns_true_for_matching_type() -> None:
    assert Object().is_instance(Object) is true


def test_is_instance_returns_false_for_non_matching_type() -> None:
    assert Object().is_instance(int) is false


def test_is_subclass_returns_true_for_direct_subclass() -> None:
    class Animal(Object):
        pass

    class Dog(Animal):
        pass

    assert Dog.is_subclass(Animal) is true


def test_is_subclass_returns_false_for_unrelated_class() -> None:
    class A(Object):
        pass

    class B(Object):
        pass

    assert A.is_subclass(B) is false


def test_is_subclass_returns_true_for_self() -> None:
    class Foo(Object):
        pass

    assert Foo.is_subclass(Foo) is true


def test_is_subclass_returns_true_for_object_root() -> None:
    class Foo(Object):
        pass

    assert Foo.is_subclass(Object) is true


def test_is_subclass_via_instance_also_works() -> None:
    class Animal(Object):
        pass

    class Dog(Animal):
        pass

    assert Dog().is_subclass(Animal) is true


def test_callable_returns_false_for_plain_object() -> None:
    assert Object().callable() is false


def test_callable_returns_true_for_callable_object() -> None:
    class CallableObj(Object):
        def __call__(self) -> None:
            pass

    assert CallableObj().callable() is true


def test_id_is_not_a_message_any_more() -> None:
    # It answered CPython's address — recycled under a live object, so two
    # distinct objects could claim the same identity. `is_identical` answers
    # the comparison it existed to enable, without materialising a number.
    # Reached through the runtime hook, not the attribute: `ty` is right that
    # the message is gone, which is the point of the test.
    obj: Any = Object()
    with pytest.raises(MessageNotUnderstood, match="does not understand #id"):
        obj.id()


def test_is_identical_answers_the_comparison_id_existed_for() -> None:
    obj = Object()
    assert obj.is_identical(obj) is true
    assert obj.is_identical(Object()) is false


def test_hash_no_longer_answers_the_raw_address() -> None:
    # `__hash__` returned `id(self)` exactly, so `x.hash()` printed the
    # pointer POOP otherwise never admits exists — and was indistinguishable
    # from the `id` message that used to sit beside it.
    obj = Object()
    assert obj.hash() == Int(hash(obj))
    assert obj.hash() != Int(id(obj))


def test_hash_returns_int() -> None:
    obj = Object()
    result = obj.hash()
    assert isinstance(result, Int)
    assert result == Int(hash(obj))


def test_get_attr_existing_attribute() -> None:
    result = Object().get_attr(Str("class_name"))
    assert callable(result)


def test_get_attr_missing_raises_attribute_error() -> None:
    with pytest.raises(AttributeError):
        Object().get_attr(Str("nonexistent"))


def test_get_attr_missing_with_default_returns_default() -> None:
    sentinel = object()
    result = Object().get_attr(Str("nonexistent"), sentinel)
    assert result is sentinel


def test_get_attr_rejects_a_private_name() -> None:
    # `_value` would hand back the raw Python primitive a POOP object wraps.
    with pytest.raises(AttributeError, match="private"):
        Int(42).get_attr(Str("_value"))


def test_get_attr_private_default_does_not_soften_the_ban() -> None:
    with pytest.raises(AttributeError, match="private"):
        Int(42).get_attr(Str("_value"), "fallback")


def test_has_attr_rejects_a_private_name() -> None:
    with pytest.raises(AttributeError, match="private"):
        List(Int(1)).has_attr(Str("_items"))


def test_set_attr_rejects_a_private_name() -> None:
    with pytest.raises(AttributeError, match="private"):
        Int(42).set_attr(Str("_value"), Int(99))


def test_set_attr_writes_to_declared_slot() -> None:
    class Container(Object):
        __slots__ = ("data",)
        data: Int

    obj = Container()
    result = obj.set_attr(Str("data"), Int(42))
    assert obj.data == Int(42)
    assert result is none


def test_set_attr_on_unknown_slot_raises_attribute_error() -> None:
    with pytest.raises(AttributeError):
        Object().set_attr(Str("nonexistent"), Int(1))


def test_a_wrapper_refuses_attached_state() -> None:
    # Three slot-less mixins used to restore the `__dict__` for 36 of the 49
    # wrappers, so a `Str` accepted state and two equal `Str`s could carry
    # different attributes.
    with pytest.raises(AttributeError) as info:
        Str("abc").set_attr(Str("x"), Int(1))
    assert str(info.value) == (
        "str is a value — it holds no state of its own; "
        "only an object of a class you defined can be given one"
    )


def test_the_refusal_names_no_dunder() -> None:
    """CPython's own says `and no __dict__ for setting new attributes`."""
    with pytest.raises(AttributeError) as info:
        List(Int(1)).set_attr(Str("tag"), Str("a"))
    assert "__dict__" not in str(info.value)


def test_a_user_class_still_accepts_state() -> None:
    # `ClassTransformer` builds user classes without `__slots__`, which is the
    # line POOP wants drawn: values hold none, objects you define hold theirs.
    class Counter(Object):
        pass

    obj = Counter()
    obj.set_attr(Str("count"), Int(1))
    assert obj.get_attr(Str("count")) == Int(1)


def test_del_attr_removes_attribute() -> None:
    class Container(Object):
        data: Int

    obj = Container()
    obj.data = Int(7)  # type: ignore[missing-attribute]
    result = obj.del_attr(Str("data"))
    assert not hasattr(obj, "data")
    assert result is none


def test_del_attr_missing_raises_attribute_error() -> None:
    with pytest.raises(AttributeError):
        Object().del_attr(Str("nonexistent"))


def test_del_attr_on_a_value_says_it_holds_no_state() -> None:
    # CPython answered `'str' object has no attribute 'zzz' and no __dict__
    # for setting new attributes` — naming the dunder `_reject_dunder` will
    # not even let a program spell. `set_attr` composed this sentence already.
    with pytest.raises(AttributeError, match="is a value — it holds no state"):
        Str("abc").del_attr(Str("zzz"))
    with pytest.raises(AttributeError, match="is a value — it holds no state"):
        Int(5).del_attr(Str("bit_length"))


def test_del_attr_on_a_stateful_object_names_the_missing_attribute() -> None:
    # The other branch: telling an object that *can* hold state that it "holds
    # no state of its own" would be false.
    class Container(Object):
        held: Int

    with pytest.raises(AttributeError, match="has no attribute 'zzz' to remove"):
        Container().del_attr(Str("zzz"))


def test_repr_method_returns_str_type() -> None:
    result = Object().repr()
    assert isinstance(result, Str)


def test_repr_method_matches_builtin_repr() -> None:
    obj = Object()
    assert obj.repr() == Str(repr(obj))


def test_repr_method_custom_str() -> None:
    class Named(Object):
        def __str__(self) -> str:
            return "Named!"

    assert Named().repr() == Str("Named!")


def test_ascii_returns_str_type() -> None:
    result = Object().ascii()
    assert isinstance(result, Str)


def test_ascii_ascii_only_object() -> None:
    result = Object().ascii()
    assert result == Str("<object>")


def test_ascii_escapes_non_ascii_chars() -> None:
    class Exotic(Object):
        def __str__(self) -> str:
            return "café"

    result = Exotic().ascii()
    assert result == Str("caf\\xe9")


def test_format_without_spec_returns_str() -> None:
    result = Int(42).format()
    assert isinstance(result, Str)
    assert result == Str("42")


def test_format_int_with_hex_spec() -> None:
    assert Int(42).format(Str("x")) == Str("2a")
    assert Float(3.14159).format(Str(".2f")) == Str("3.14")
    # Str overrides Object.format with str.format template semantics,
    # so the "apply a spec to a string" case is written
    # via the template form instead of Str("abc").format(Str(">5")).
    assert Str("{:>5}").format(Str("abc")) == Str("  abc")


def test_format_invalid_spec_raises_value_error() -> None:
    with pytest.raises(ValueError):
        Int(42).format(Str("?invalid"))


class _Formats(Object):
    """Fails from inside its own format, with whatever it was built on."""

    __slots__ = ("_failure",)

    def __init__(self, failure: Exception) -> None:
        super().__init__()
        self._failure = failure

    def __format__(self, spec: str) -> str:
        raise self._failure


def test_format_lets_a_poop_refusal_through() -> None:
    # It answered `takes no format spec` for every `TypeError`, hiding the
    # refusal a class's own format raises.
    with pytest.raises(TypeError, match=r"^mine$"):
        _Formats(mirrors.TypeError("mine")).format(Str("z"))


@pytest.mark.parametrize("through", ["message", "template"])
def test_format_leaves_an_unrelated_native_type_error_as_it_is(through: str) -> None:
    # Neither spelling claims a `TypeError` that is not CPython's `unsupported
    # format string`; the template spelling used to answer it as a
    # `ValueError`.
    failing = _Formats(TypeError("unrelated"))
    with pytest.raises(TypeError, match=r"^unrelated$") as info:
        if through == "message":
            failing.format(Str("z"))
        else:
            Str("{:z}").format(failing)
    assert type(info.value) is TypeError


def test_format_with_poop_none_treats_as_no_spec() -> None:
    assert Int(42).format(none) == Str("42")


def test_print_accepts_poop_none_for_end(capsys: pytest.CaptureFixture[str]) -> None:
    Int(7).print(end=none)
    captured = capsys.readouterr()
    assert captured.out == "7\n"


def test_print_accepts_poop_none_for_flush(capsys: pytest.CaptureFixture[str]) -> None:
    Int(7).print(flush=none)
    captured = capsys.readouterr()
    assert captured.out == "7\n"


def test_dir_returns_list_of_str() -> None:
    result = Object().dir()
    assert isinstance(result, List)
    assert all(isinstance(item, Str) for item in result._items)


def test_dir_contains_known_method() -> None:
    result = Object().dir()
    assert Str("class_name") in result._items


def test_dir_hides_private_and_dunder_names() -> None:
    # The introspection substitute must not surface `_`-prefixed internals —
    # dunders or privates (including the mangled `_poop_*` bindings).
    result = Object().dir()
    assert all(not str(name).startswith("_") for name in result._items)


def test_str_default() -> None:
    assert str(Object()) == "<object>"


def test_repr_delegates_to_str() -> None:
    obj = Object()
    assert repr(obj) == str(obj)


def test_eq_same_object_returns_true() -> None:
    obj = Object()
    assert obj == obj
    result = obj.__eq__(obj)
    assert result is true


def test_eq_different_objects_returns_false() -> None:
    a, b = Object(), Object()
    result = a.__eq__(b)
    assert result is false


def test_ne_same_object_returns_false() -> None:
    obj = Object()
    result = obj.__ne__(obj)
    assert result is false


def test_ne_different_objects_returns_true() -> None:
    a, b = Object(), Object()
    result = a.__ne__(b)
    assert result is true


# --- a non-Str name answers CPython's TypeError, never #_value ---


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(lambda bad: Int(42).get_attr(bad), id="get_attr"),
        pytest.param(lambda bad: Int(42).has_attr(bad), id="has_attr"),
        pytest.param(lambda bad: Int(42).set_attr(bad, Int(1)), id="set_attr"),
        pytest.param(lambda bad: Int(42).del_attr(bad), id="del_attr"),
    ],
)
def test_attr_accessors_reject_a_non_str_name_faithfully(call: Any) -> None:
    # Reading `name._value` answered `list does not understand #_value` — a
    # POOP internal, out of the substitute `no_getattr` points at.
    bad: Any = List(Int(1))
    with pytest.raises(TypeError, match="attribute name must be string, not 'list'"):
        call(bad)


def test_get_attr_default_does_not_soften_a_non_str_name() -> None:
    bad: Any = List(Int(1))
    with pytest.raises(TypeError, match="attribute name must be string"):
        Int(42).get_attr(bad, "fallback")


def test_assert_takes_any_object_as_the_message() -> None:
    # CPython's `assert x, msg` accepts any object; reading `message._value`
    # leaked instead.
    bad: Any = List(Int(1))
    with pytest.raises(AssertionError) as info:
        false.assert_(bad)
    assert "_value" not in str(info.value)


# --- a method fetched by name reads back as a Block ---


def test_get_attr_answers_a_block_for_a_method() -> None:
    # The bound method CPython answers understands no message: `m.print()`
    # raised Python's own AttributeError. Block is what a lambda is already
    # wrapped in, so a method reads back as the same kind of object.
    method = Str("abc").get_attr(Str("upper"))
    assert isinstance(method, Block)
    assert method() == Str("ABC")
    assert method.class_name() == Str("function")


def test_get_attr_leaves_state_alone() -> None:
    class Container(Object):
        __slots__ = ("data",)
        data: Int

    obj = Container()
    obj.set_attr(Str("data"), Int(42))
    assert obj.get_attr(Str("data")) == Int(42)


def test_get_attr_leaves_a_non_callable_answer_alone() -> None:
    # State answers a POOP object already — wrapping it would be wrong. This
    # used to read `Int(5).get_attr(Str("real"))`, back when `real` was a
    # `@property` and so answered an `Int` rather than the block every other
    # message answers; it is a plain method now.
    class Container(Object):
        __slots__ = ("data",)
        data: Int

    obj = Container()
    obj.set_attr(Str("data"), Int(5))
    assert obj.get_attr(Str("data")) == Int(5)


def test_get_attr_does_not_wrap_the_default() -> None:
    sentinel = object()
    assert Int(5).get_attr(Str("nonexistent"), sentinel) is sentinel


# `set_attr` and `del_attr` composed POOP's sentence; the plain
# assignment leaked CPython's, which carried a dunder, the quoted class spelling
# `'str' object`, and advice about a `__dict__` the reader cannot inspect
# because `no_dunder_attribute` refuses the name.
@pytest.mark.parametrize(
    "source",
    [
        '"abc".x = 5',
        "(5).x = 5",
        "(2.5).x = 5",
        "[1, 2].x = 5",
        '{"a": 1}.x = 5',
        "{1, 2}.x = 5",
        "(1, 2).x = 5",
        'b"ab".x = 5',
        "True.x = 5",
        "None.x = 5",
    ],
)
def test_a_value_refuses_the_plain_assignment(source: str) -> None:
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source + "\n")
    message = str(info.value)
    assert "is a value — it holds no state of its own" in message
    # The three things CPython's sentence carried.
    assert "__dict__" not in message
    assert "' object" not in message


def test_both_spellings_answer_the_same_sentence() -> None:
    def failure(source: str) -> str:
        with pytest.raises(PoopError) as info:
            Interpreter().run_source(source + "\n")
        return str(info.value)

    assert failure('"abc".x = 5') == failure('"abc".set_attr("x", 5)')


def test_a_user_object_still_takes_both_spellings() -> None:
    Interpreter().run_source(
        "class C(Object):\n"
        "    pass\n"
        "c = C()\n"
        "c.x = 5\n"
        "c.x.print()\n"
        'c.set_attr("y", 6)\n'
        "c.y.print()\n"
    )


def test_an_object_writing_its_own_slot_still_works() -> None:
    # Out of scope deliberately: `self._balance = balance` inside a method is
    # how a POOP object holds its own state, and nothing at the assignment site
    # can tell that from a caller reaching into someone else's.
    Interpreter().run_source(
        "class C(Object):\n"
        "    def init(self, v):\n"
        "        self._v = v\n"
        "        return self\n"
        "    def v(self):\n"
        "        return self._v\n"
        "C().init(7).v().print()\n"
    )


# `get_attr` takes one optional default, as `getattr` does. `*default` let a
# third argument reach the builtin, which refused it as `getattr expected at
# most 3 arguments, got 4` — the call `no_getattr` bans, named by its
# substitute.


def test_get_attr_answers_the_default_for_a_missing_name() -> None:
    assert Int(5).get_attr(Str("nope"), Int(7)) == Int(7)


def test_get_attr_refuses_two_defaults_without_naming_getattr() -> None:
    with pytest.raises(TypeError) as info:
        Int(5).get_attr(Str("nope"), Int(1), Int(2))  # ty: ignore[too-many-positional-arguments]
    message = str(info.value)
    assert message == (
        "object.get_attr() takes from 2 to 3 positional arguments but 4 were given"
    )
    assert "getattr" not in message


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("(5).print(end=5)", "#print's end must be a str, got an int"),
        ("[1].print(sep=5)", "#print's sep must be a str, got an int"),
        ('ValueError("x").print(end=[])', "#print's end must be a str, got a list"),
    ],
    ids=["end", "sep", "exception_end"],
)
def test_print_checks_end_and_sep_in_poops_words(source: str, expected: str) -> None:
    # `_unwrap` passed anything through to `builtins.print`, which answered
    # `end must be None or a string, not int` — no receiver, no message.
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source)
    assert info.value.message == f"TypeError: {expected}"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('"x".print(5)', "object.print() takes 1 positional argument but 2 were given"),
        (
            '(5).print("x", end="")',
            "object.print() takes 1 positional argument but 2 positional "
            "arguments (and 1 keyword-only argument) were given",
        ),
        ("[1].print(5)", "list.print() takes 1 positional argument but 2 were given"),
        ("int.print(5)", "int.print() takes 1 positional argument but 2 were given"),
    ],
    ids=["str", "with_end", "list", "class"],
)
def test_print_takes_end_sep_and_flush_by_keyword_only(
    source: str, expected: str
) -> None:
    # As CPython's `print`: a positional `end` used to be read as one, so
    # `(5).print("x")` printed `5x` and `(5).print("x", end="")` answered
    # `object.print() got multiple values for argument 'end'`.
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source + "\n")
    assert info.value.message == f"TypeError: {expected}"


# The paired null test — Smalltalk's `ifNil:ifNotNil:`, the shape `Boolean`
# has as `if_true_if_false`. Chaining cannot express it: `x.if_not_none(…)
# .if_none(…)` sends the second message to the first block's answer.


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('(5).if_none_if_not_none(lambda: "absent", lambda x: x + 1).print()', "6"),
        ('(5).if_none_if_not_none(lambda: "absent", lambda x: None).print()', "None"),
        ('(5).if_not_none_if_none(lambda x: x + 1, lambda: "absent").print()', "6"),
        (
            'int.if_none_if_not_none(lambda: "absent", lambda k: k.name()).print()',
            "int",
        ),
        (
            'int.if_not_none_if_none(lambda k: k.name(), lambda: "absent").print()',
            "int",
        ),
    ],
    ids=["present", "present_answers_none", "swapped", "class", "class_swapped"],
)
def test_the_paired_null_test_on_a_present_value(
    source: str, expected: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(source)
    assert capsys.readouterr().out.strip() == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "(5).if_none_if_not_none(5, lambda x: x)",
            "#if_none_if_not_none expects a block, got an int — "
            "write .if_none_if_not_none(lambda: …, lambda value: …)",
        ),
        (
            "(5).if_not_none_if_none(lambda x: x, 5)",
            "#if_not_none_if_none expects a block, got an int — "
            "write .if_not_none_if_none(lambda value: …, lambda: …)",
        ),
        (
            "int.if_none_if_not_none(5, lambda k: k)",
            "#if_none_if_not_none expects a block, got an int — "
            "write .if_none_if_not_none(lambda: …, lambda value: …)",
        ),
    ],
    ids=["none_block", "swapped_none_block", "class"],
)
def test_the_branch_not_taken_is_still_checked(source: str, expected: str) -> None:
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source)
    assert info.value.message == f"TypeError: {expected}"


def test_the_chained_form_runs_on_the_blocks_answer(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The gap the pair closes: a present value whose block answers `none`
    # fires the absent branch when chained.
    Interpreter().run_source(
        '(5).if_not_none(lambda x: None).if_none(lambda: "ran").print()'
    )
    assert capsys.readouterr().out == "ran\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "(5).if_not_none(5)",
            "#if_not_none expects a block, got an int — write .if_not_none(lambda value: …)",
        ),
        (
            "None.if_not_none(5)",
            "#if_not_none expects a block, got an int — write .if_not_none(lambda value: …)",
        ),
        (
            "(5).if_not_none_if_none(5, lambda: 1)",
            "#if_not_none_if_none expects a block, got an int — "
            "write .if_not_none_if_none(lambda value: …, lambda: …)",
        ),
    ],
    ids=["object", "none", "swapped_pair"],
)
def test_the_null_tests_hint_the_receivers_value_as_value(
    source: str, expected: str
) -> None:
    # The argument is the receiver's own value, not an element of a
    # collection: `value`, as `else_` names the value it hands on. It was
    # `item` here and `x` in the pairs, two names for one role.
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(source + "\n")
    assert info.value.message == f"TypeError: {expected}"


# --- an assignment to a property, by either spelling ---

_COMPUTED = (
    "class A(Object):\n    @property\n    def p(self):\n        return 1\na = A()\n"
)
_NOT_ASSIGNED = (
    "AttributeError: A computes #p — it cannot be assigned; "
    "change the state it is computed from"
)


@pytest.mark.parametrize("send", ["a.p = 5", 'a.set_attr("p", 5)'])
def test_an_assignment_to_a_property_is_refused_in_poops_words(send: str) -> None:
    # The plain assignment offered a setter no program can write, and
    # `set_attr` said `A is a value`, of a class the program defined.
    with pytest.raises(PoopError) as info:
        Interpreter().run_source(_COMPUTED + send + "\n")
    assert info.value.message == _NOT_ASSIGNED


def test_an_object_with_a_property_still_takes_other_state(
    capsys: pytest.CaptureFixture[str],
) -> None:
    Interpreter().run_source(_COMPUTED + "a.count = 5\na.count.print()\n")
    assert capsys.readouterr().out == "5\n"
