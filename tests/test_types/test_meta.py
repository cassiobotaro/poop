import re
import warnings
from typing import Any

import pytest

from poop.errors import ExecutionError, PoopError, ValidationError
from poop.interpreter import Interpreter
from poop.transformers import DEFAULT_NAMESPACE
from poop.transformers.int import IntTransformer
from poop.transformers.list import ListTransformer
from poop.types.block import Block
from poop.types.boolean import Boolean, false, true
from poop.types.exceptions import MIRRORS, PoopExcMeta
from poop.types.int import Int
from poop.types.list import List
from poop.types.meta import _PROTOCOL_SLOTS, PoopMeta, class_side
from poop.types.none import none
from poop.types.object import MessageNotUnderstood, Object
from poop.types.string import Str
from tests.test_cloak import _classes


class _Animal(Object):
    __slots__ = ()

    def speak(self) -> Str:
        return Str("...")


class _Dog(_Animal):
    __slots__ = ()

    def speak(self) -> Str:
        return Str("woof")


class _Unrelated(Object):
    __slots__ = ()


def test_a_class_answers_print_instead_of_failing_to_bind() -> None:
    # `Foo.print()` used to answer "Object.print() missing 1 required
    # positional argument: 'self'" — Python failing to bind, not POOP refusing.
    _Dog.print()


def test_a_class_side_message_read_without_a_call_is_a_block() -> None:
    # It was a `functools.partial`, so `int.name.print()` answered
    # `'functools.partial' object has no attribute 'print'`.
    assert isinstance(_Dog.name, Block)
    assert _Dog.name.class_name() == Str("block")
    assert Interpreter().run_source("int.name.print()") is None


def test_two_reads_of_a_class_side_message_are_equal() -> None:
    assert _Dog.name == _Dog.name
    assert _Dog.name != _Animal.name


def test_a_class_answers_its_name() -> None:
    assert _Dog.name() == Str("_Dog")


def test_a_class_answers_its_superclass_as_a_class_not_a_name() -> None:
    superclass = _Dog.superclass()
    assert superclass is _Animal
    assert superclass.name() == Str("_Animal")


def test_the_root_answers_none_for_superclass() -> None:
    # Smalltalk answers nil for `Object superclass`, which also keeps the raw
    # Python `object` underneath out of reach.
    assert Object.superclass() is none


def test_a_class_answers_has_attr() -> None:
    assert _Dog.has_attr(Str("speak")) is true
    assert _Dog.has_attr(Str("fly")) is false


def test_a_class_has_attr_rejects_private_and_dunder() -> None:
    # The class side must guard like the instance side, not answer freely.
    with pytest.raises(AttributeError, match="private"):
        _Dog.has_attr(Str("_data"))
    with pytest.raises(AttributeError):
        _Dog.has_attr(Str("__dict__"))


def test_a_class_get_attr_rejects_a_private_name() -> None:
    with pytest.raises(AttributeError, match="private"):
        _Dog.get_attr(Str("_data"))


@pytest.mark.parametrize("receiver", ["str", '"abc"', "Foo", "Foo()"])
@pytest.mark.parametrize("message", ["get_attr", "has_attr"])
def test_init_is_refused_on_both_sides(receiver: str, message: str) -> None:
    # The class side kept its own copy of the guard and, with it, the
    # `super().__init__` carve-out the instance side had closed — so
    # `str.get_attr("__init__")(s, "ZAP")` re-ran the constructor on a live
    # `Str` and stranded the entry a `Dict` held under it.
    source = f'class Foo:\n    pass\n{receiver}.{message}("__init__")'
    with pytest.raises(ExecutionError, match="__init__ is forbidden"):
        Interpreter().run_source(source)


def test_instances_still_get_the_instance_side() -> None:
    # The metaclass must not shadow instance messages: lookup on an instance
    # never consults the metaclass.
    assert _Dog().speak() == Str("woof")
    assert isinstance(_Dog().has_attr(Str("speak")), Boolean)


def test_class_side_wins_over_a_same_named_instance_method() -> None:
    # `Object.print` sits in _Dog's MRO, which is searched before the
    # metaclass. Only a data descriptor is consulted first — this asserts the
    # class side is one.
    class _Named(Object):
        __slots__ = ()

        def name(self) -> Str:
            return Str("instance name")

    assert _Named.name() == Str("_Named")
    assert _Named().name() == Str("instance name")


def test_class_answers_the_class_object_itself() -> None:
    assert Int(5).class_() is Int


def test_class_name_is_the_class_answering_its_own_name() -> None:
    assert Int(5).class_name() == Int.name()
    assert Int(5).class_name() == Str("int")


def test_unknown_message_to_a_class_speaks_smalltalk_too() -> None:
    # Instances got doesNotUnderstand first; classes answered Python's
    # "type object 'Foo' has no attribute 'frobnicate'" until the metaclass
    # carried the hook.
    with pytest.raises(MessageNotUnderstood, match="_Dog does not understand"):
        _Dog.frobnicate()


def test_unknown_message_to_a_class_maps_smalltalk_selectors() -> None:
    with pytest.raises(MessageNotUnderstood, match="#printNl is #print here"):
        _Dog.printNl()


def test_a_class_gets_no_selector_hint_it_cannot_honour() -> None:
    # `size` maps to `len`, which a class does not answer — do not promise it.
    with pytest.raises(MessageNotUnderstood, match=":methods"):
        _Dog.size()


def test_the_metaclass_propagates_without_being_declared() -> None:
    # ClassTransformer routes every user class through Object, so nothing has
    # to name PoopMeta for a class to answer.
    assert isinstance(_Dog, PoopMeta)
    assert isinstance(Int, PoopMeta)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("is_none", false),
        ("not_none", true),
        ("not_", false),
        ("callable", true),
    ],
)
def test_a_class_answers_the_boolean_protocol(message: str, expected: Boolean) -> None:
    assert getattr(_Dog, message)() is expected


def test_a_class_answers_hash_as_an_int() -> None:
    # `hash(Foo)` answers "hash() is forbidden — use obj.hash() instead" while
    # `Foo.hash()` answered a binding error: the ban named a substitute that
    # did not exist on that receiver.
    assert _Dog.hash() == Int(hash(_Dog))


def test_a_class_reprs_as_its_name_like_print_does() -> None:
    # Not builtins.repr(cls), which answers `<class 'builtins._Dog'>` — Python's
    # vocabulary inside a POOP message's answer.
    assert _Dog.repr() == Str("_Dog")
    assert _Dog.ascii() == Str("_Dog")


def test_a_class_ascii_escapes_a_non_ascii_name() -> None:
    class Ação(Object):  # noqa: PLC2401 — the non-ASCII name is the point
        __slots__ = ()

    assert Ação.repr() == Str("Ação")
    assert Ação.ascii() == Str("A\\xe7\\xe3o")


def test_a_class_answers_dir_as_poop_strings() -> None:
    names = _Dog.dir()
    assert isinstance(names, List)
    assert all(isinstance(n, Str) for n in names._items)


def _dir(cls: Any) -> list[str]:
    """The messages `cls` lists, as plain strings.

    `Any`, not `PoopMeta`: `MIRRORS` is a `dict[str, type[Exception]]`, and a
    class object cannot be narrowed to the metaclass that answers `dir`.
    """
    return [str(name) for name in cls.dir()._items]


def test_a_class_lists_every_class_side_message_it_answers() -> None:
    # `type.__dir__` walks the class's own MRO only, so the whole class side
    # was reachable by typing and invisible to every discovery surface.
    answered = [
        name
        for name, attr in vars(PoopMeta).items()
        if isinstance(attr, class_side) and not attr.refuses
    ]
    listed = _dir(_Dog)
    assert set(answered) <= set(listed)
    # The two the merge exists for: no instance-side method spells either.
    assert "name" in listed
    assert "superclass" in listed


def test_a_class_does_not_list_the_messages_it_refuses() -> None:
    # Offering `mro` would name a message that answers "that is Python's".
    listed = _dir(_Dog)
    assert "mro" not in listed


def test_a_class_lists_each_message_once() -> None:
    # The builtin `dir` sorts what `__dir__` answers but does not dedupe, so
    # every name `Object` also spells came back twice.
    listed = _dir(_Dog)
    assert len(listed) == len(set(listed))


def test_only_an_exception_class_lists_raise() -> None:
    # `raise_` is a message on `PoopExcMeta` and a refusal on `PoopMeta`, so
    # the merge has to resolve it per receiver, nearest metaclass first.
    assert "raise_" in _dir(MIRRORS["ValueError"])
    assert "raise_" not in _dir(_Dog)


def test_a_class_answers_format() -> None:
    assert _Dog.format() == Str("_Dog")
    assert _Dog.format(Str(">6")) == Str("  _Dog")


def test_a_class_refuses_class_and_class_name_naming_the_right_message() -> None:
    # Smalltalk answers the metaclass here; POOP has none to answer with, since
    # PoopMeta is not itself a POOP class. Answering `_Dog` would make
    # class_name mean one thing on an instance and another on a class.
    for message in ("class_", "class_name"):
        with pytest.raises(MessageNotUnderstood, match="a class answers #name"):
            getattr(_Dog, message)()


def test_poop_meta_is_not_itself_a_poop_class() -> None:
    # Which is why class_() cannot answer it: it would leak the raw class
    # object the class side exists to remove.
    assert not isinstance(PoopMeta, PoopMeta)


def test_instances_keep_the_instance_side_for_all_of_them() -> None:
    dog = _Dog()
    assert dog.class_() is _Dog
    assert dog.class_name() == Str("_Dog")
    assert dog.is_none() is false
    assert isinstance(dog.hash(), Int)


def test_a_class_answers_identity() -> None:
    # `Foo is Bar` is banned (no_is); `Foo.is_identical(Bar)` is the substitute
    # and answered a binding error until now.
    assert _Dog.is_identical(_Dog) is true
    assert _Dog.is_identical(_Animal) is false
    assert _Dog.not_identical(_Animal) is true


def test_a_class_answers_is_instance() -> None:
    # A class is an instance of its metaclass, not of its bases — so a class is
    # not an instance of Object, though it is a subclass of it.
    assert _Dog.is_instance(PoopMeta) is true
    assert _Dog.is_instance(Object) is false
    assert _Dog.is_subclass(Object) is true


@pytest.mark.parametrize(
    ("kinds", "answer"),
    [
        ("(str, LookupError)", "True"),
        ("(str, int)", "False"),
        ("()", "False"),
        ("(str, (int, LookupError))", "True"),
    ],
)
def test_is_subclass_takes_a_tuple_of_classes(
    kinds: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    Interpreter().run_source(f"KeyError.is_subclass({kinds}).print()")
    assert capsys.readouterr().out == f"{answer}\n"


def test_is_subclass_refuses_what_is_no_class_in_a_tuple() -> None:
    sentence = "#is_subclass expects a class, got an int"
    with pytest.raises(ExecutionError, match=sentence):
        Interpreter().run_source("KeyError.is_subclass((str, 5))")


@pytest.mark.parametrize(
    ("question", "answer"),
    [
        ("(1).is_instance((str, int))", "True"),
        ("(1).is_instance((str, list))", "False"),
        ("(1).is_instance(())", "False"),
        ("(1).is_instance((str, (list, int)))", "True"),
        ("A().is_instance((str, ValueError))", "True"),
        ("ValueError('x').is_instance((str, Exception))", "True"),
        ("A.is_instance((str, ValueError))", "False"),
    ],
)
def test_is_instance_takes_a_tuple_of_classes(
    question: str, answer: str, capsys: pytest.CaptureFixture[str]
) -> None:
    source = f"class A(ValueError):\n    pass\n\n{question}.print()"
    Interpreter().run_source(source)
    assert capsys.readouterr().out == f"{answer}\n"


@pytest.mark.parametrize("asked", ["(1)", "int"])
def test_is_instance_refuses_what_is_no_class_in_a_tuple(asked: str) -> None:
    sentence = "#is_instance expects a class, got an int"
    with pytest.raises(ExecutionError, match=sentence):
        Interpreter().run_source(f"{asked}.is_instance((str, 5))")


def test_a_class_answers_the_none_protocol_as_never_none() -> None:
    assert _Dog.if_none(lambda: 0) is _Dog
    assert _Dog.if_not_none(lambda c: c.name()) == Str("_Dog")


def test_a_class_assert_always_holds() -> None:
    # A class is always truthy, so assert_ answers the class.
    assert _Dog.assert_() is _Dog


def test_a_class_answers_attribute_access() -> None:
    class _Box(Object):
        __slots__ = ()

    _Box.set_attr(Str("tag"), Int(7))
    assert _Box.get_attr(Str("tag")) == Int(7)
    assert _Box.has_attr(Str("tag")) is true
    _Box.del_attr(Str("tag"))
    assert _Box.has_attr(Str("tag")) is false


def test_class_side_attr_access_keeps_the_dunder_guard() -> None:
    # no_dunder_attribute's runtime half must hold on the class side too.
    for name in ("__dict__", "__class__"):
        with pytest.raises(AttributeError, match="forbidden"):
            _Dog.get_attr(Str(name))


def test_the_isinstance_ban_now_names_a_message_that_exists() -> None:
    # A ban naming a substitute that does not exist, for the last such message:
    # `isinstance(Foo, T)` is banned and points at `Foo.is_instance(T)`.
    with pytest.raises(ValidationError, match="obj.is_instance"):
        Interpreter().run_source(
            "class Foo:\n    def m(self):\n        isinstance(Foo, Foo)\n"
        )
    assert _Dog.is_instance(Object) is false


def test_class_side_accessed_on_metaclass_returns_the_descriptor() -> None:
    # Reached via the metaclass itself (instance is None): the descriptor
    # answers itself rather than a bound partial.
    assert isinstance(PoopMeta.__dict__["name"], class_side)
    assert PoopMeta.name is PoopMeta.__dict__["name"]


def test_class_side_message_cannot_be_reassigned_with_a_message() -> None:
    # A block or method put over a class-side name would shadow the message;
    # a plain value is the class's own attribute, as in Python (ADR 277).
    class _Thing(Object):
        __slots__ = ()

    def _method(self: object) -> None:
        del self

    with pytest.raises(AttributeError) as info:
        _Thing.name = _method
    assert str(info.value) == "#name is answered by every class — it cannot be rebound"


def test_the_set_attr_spelling_lands_on_the_same_sentence() -> None:
    # Both spellings of the mistake — the assignment and the sanctioned
    # substitute — land on the same refusal.
    class _Thing(Object):
        __slots__ = ()

    with pytest.raises(AttributeError, match="it cannot be rebound"):
        _Thing.set_attr(Str("name"), Block(lambda: Int(5)))


def test_a_builtin_class_side_name_cannot_take_a_value() -> None:
    with pytest.raises(AttributeError, match="it cannot be rebound"):
        Int.name = Int(5)


def test_a_program_class_holds_a_plain_value_under_a_class_side_name() -> None:
    # `name = "anon"` in a class body, or a dataclass field's default, is the
    # class's own attribute in Python, and the class side gives way (ADR 277).
    class _Thing(Object):
        __slots__ = ()

    _Thing.name = Int(5)
    assert _Thing.name == Int(5)
    del _Thing.name
    assert _Thing.name() == Str("_Thing")


def test_a_subclass_reads_the_value_its_parent_holds() -> None:
    class _Parent(Object):
        __slots__ = ()
        superclass = Str("held")

    class _Child(_Parent):
        __slots__ = ()

    assert _Child.superclass == Str("held")


def test_a_subclass_method_stands_the_class_side_back_in_front() -> None:
    class _Parent(Object):
        __slots__ = ()
        name = Str("held")

    class _Child(_Parent):
        __slots__ = ()

        def name(self) -> Str:
            return Str("instance")

    assert _Child.name() == Str("_Child")


def test_a_value_inherited_is_not_removed_through_the_subclass() -> None:
    class _Parent(Object):
        __slots__ = ()
        name = Str("held")

    class _Child(_Parent):
        __slots__ = ()

    with pytest.raises(AttributeError, match="it cannot be rebound"):
        del _Child.name


def test_a_nested_class_is_a_value() -> None:
    class _Outer(Object):
        __slots__ = ()

        class name(Object):  # noqa: N801 — the class-side name under test
            __slots__ = ()

    assert _Outer.name.name() == Str("name")


def test_del_attr_on_a_class_side_message_lands_on_the_same_sentence(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `PoopMeta.__delattr__` refuses a class-side name before `type` is asked.
    Interpreter().run_source(
        "class Foo(Object):\n"
        "    pass\n"
        'Try(lambda: Foo.del_attr("name")).except_(\n'
        "    AttributeError, lambda e: e.print()\n"
        ").run()\n"
        "Foo.name().print()\n"
    )
    assert capsys.readouterr().out == (
        "AttributeError: #name is answered by every class — it cannot be rebound\nFoo\n"
    )


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(lambda bad: _Dog.get_attr(bad), id="get_attr"),
        pytest.param(lambda bad: _Dog.has_attr(bad), id="has_attr"),
        pytest.param(lambda bad: _Dog.set_attr(bad, Int(1)), id="set_attr"),
        pytest.param(lambda bad: _Dog.del_attr(bad), id="del_attr"),
    ],
)
def test_the_class_side_rejects_a_non_str_name_faithfully(call: Any) -> None:
    # One ban, one message: the class side leaked `#_value` for a non-Str name
    # exactly as the instance side did.
    bad: Any = List(Int(1))
    with pytest.raises(TypeError, match="attribute name must be string, not 'list'"):
        call(bad)


def test_the_class_side_answers_a_block_for_a_method() -> None:
    # Same wrap as the instance side; the unbound function takes its receiver
    # explicitly, as it does in Python.
    speak = _Dog.get_attr(Str("speak"))
    assert isinstance(speak, Block)
    assert speak(_Dog()) == Str("woof")


def test_the_class_side_leaves_a_poop_class_alone() -> None:
    # A class is callable but is already an object with its own protocol.
    assert _Dog.get_attr(Str("superclass"))() is _Animal  # ty: ignore[not-callable]


def test_a_class_refuses_mro_naming_superclass() -> None:
    # `type.mro` arrived with the metaclass and answered a raw Python list of
    # raw classes — `__mro__` under a spelling no_dunder_attribute cannot see,
    # holding the Python `object` that `superclass` stops short of on purpose.
    with pytest.raises(MessageNotUnderstood, match="a class answers #superclass"):
        _Dog.mro()


def test_refusing_mro_does_not_break_class_creation() -> None:
    # CPython calls the metaclass's `mro` to compute a new class's MRO, so an
    # unconditional refusal would break every `class` statement in the
    # language. Building a fresh subclass here is the regression test.
    class _Puppy(_Dog):
        __slots__ = ()

    assert _Puppy.superclass() is _Dog
    assert _Puppy().speak() == Str("woof")
    with pytest.raises(MessageNotUnderstood, match="a class answers #superclass"):
        _Puppy.mro()


def test_mro_is_not_reachable_from_poop_source() -> None:
    # Invisible to `dir()` — `type.__dir__` does not merge the metaclass's
    # names — so nothing taught it and nothing stopped it.
    with pytest.raises(ExecutionError, match="is Python's"):
        Interpreter().run_source("Object.mro()")


def test_a_poop_builtin_refuses_to_have_its_messages_changed() -> None:
    # `__slots__` keeps state off the instance side; the class side had no
    # equivalent, so `class_()` was a route to rewriting the language.
    for cls in (Str, Int, List, Object):
        with pytest.raises(AttributeError, match="is a POOP builtin"):
            cls.set_attr(Str("zzz"), Int(1))
        with pytest.raises(AttributeError, match="is a POOP builtin"):
            cls.del_attr(Str("zzz"))


def test_a_mirror_refuses_too() -> None:
    # The mirrors are cloaked into `builtins` like every other wrapper.
    # `MIRRORS` is annotated `type[Exception]`, which knows nothing of the
    # class side, so the receiver is widened here rather than at the source.
    mirror: Any = MIRRORS["ValueError"]
    with pytest.raises(AttributeError, match="is a POOP builtin"):
        mirror.set_attr(Str("zzz"), Int(1))


def test_a_class_the_program_defined_still_takes_one() -> None:
    # The distinction is the one `Object.set_attr` already draws for
    # instances: only a class you defined can be given state.
    class _Crate(Object):
        __slots__ = ()

    _Crate.set_attr(Str("tag"), Int(7))
    assert _Crate.get_attr(Str("tag")) == Int(7)
    _Crate.del_attr(Str("tag"))
    assert _Crate.has_attr(Str("tag")) is false


def test_the_name_is_checked_before_the_receiver() -> None:
    # A forbidden *name* answers the ban it broke, on every receiver — the
    # builtin refusal must not swallow the dunder one.
    with pytest.raises(AttributeError, match="forbidden"):
        Str.set_attr(Str("__dict__"), Int(1))


def test_a_builtin_cannot_be_rewritten_from_poop_source() -> None:
    # The end-to-end spelling: `class_()` is the sanctioned way to reach a
    # class, and `no_getattr` names set_attr/del_attr as the substitutes.
    interpreter = Interpreter()
    for source in (
        '"abc".class_().del_attr("upper")',
        '(5).class_().set_attr("bit_length", lambda self: 1)',
    ):
        with pytest.raises(ExecutionError, match="is a POOP builtin"):
            interpreter.run_source(source)


# --- comparing two classes is a message, not a Python operator ---
#
# `Object.__eq__` answers a `Boolean`; a class is compared by its metaclass,
# and nothing defined the message there — so `int == int` handed a raw Python
# `bool` back to user code, which answered `'bool' object has no attribute
# 'print'`.


def test_class_equality_answers_a_poop_boolean() -> None:
    assert isinstance(_Dog == _Dog, Boolean)
    assert (_Dog == _Dog) is true
    assert (_Dog == _Animal) is false


def test_class_inequality_answers_a_poop_boolean() -> None:
    assert isinstance(_Dog != _Animal, Boolean)
    assert (_Dog != _Animal) is true
    assert (_Dog != _Dog) is false


def test_a_wrapper_equals_the_bare_name_that_spells_it() -> None:
    # `class_()` answers the wrapper, a bare `int` the alias built on it, so
    # `(5).class_() == int` was False for two objects that both say `int`.
    alias = IntTransformer.BINDINGS["_poop_int_cls"]
    assert (Int(5).class_() == alias) is true
    assert (alias == Int(5).class_()) is true


def test_a_class_compared_with_a_non_class_is_simply_unequal() -> None:
    assert (_Dog == Int(5)) is false
    assert (_Dog != Int(5)) is true


def test_identity_still_separates_the_wrapper_from_its_alias() -> None:
    # `is_identical` asks identity, and those really are two objects — the
    # question `==` answers is the other one.
    alias = IntTransformer.BINDINGS["_poop_int_cls"]
    assert Int(5).class_().is_identical(alias) is false


def test_a_poop_class_is_still_hashable() -> None:
    # Defining `__eq__` drops `__hash__`, and `NATIVE_TO_POOP` keys on classes.
    assert len({_Dog, _Animal, _Dog}) == 2


# --- the protocol slots a program is allowed to define ---
#
# A POOP method can only return POOP values, and CPython reads these slots
# itself and demands a native — so every one of them was unsatisfiable from
# inside the language, with a sentence that contradicted itself
# (`__str__ returned non-string (type str)`).


def _run(source: str) -> None:
    Interpreter().run_source(source)


def _printed(source: str, capsys: pytest.CaptureFixture[str]) -> str:
    _run(source)
    return capsys.readouterr().out.strip()


def test_a_user_class_can_define_how_it_prints(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class P(Object):\n"
        "    def __str__(self):\n"
        '        return "P!"\n'
        "P().print()\n"
        "str(P()).print()\n"
    )
    assert _printed(source, capsys) == "P!\nP!"


def test_a_user_class_can_define_its_repr(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class P(Object):\n"
        "    def __repr__(self):\n"
        '        return "<P>"\n'
        "P().repr().print()\n"
    )
    assert _printed(source, capsys) == "<P>"


def test_a_user_class_can_define_its_truth(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class P(Object):\n"
        "    def __bool__(self):\n"
        "        return False\n"
        "P().not_().print()\n"
    )
    assert _printed(source, capsys) == "True"


def test_a_user_class_can_define_its_hash(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class P(Object):\n"
        "    def __hash__(self):\n"
        "        return 7\n"
        "{P(), P()}.len().print()\n"
    )
    # Two instances hashing alike still differ by identity, as in Python.
    assert _printed(source, capsys) == "2"


def test_a_class_with_only_a_repr_prints_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Python's `object.__str__` answers the `repr`; POOP's printed `<R>`
    # (`doc/adr/0290-a-class-that-writes-only-repr-prints-it.md`).
    source = (
        "class R(Object):\n"
        "    def __repr__(self):\n"
        '        return "R!"\n'
        "class S(R):\n"
        "    def __repr__(self):\n"
        '        return "S!"\n'
        "R().print()\n"
        "[R(), S()].print()\n"
        "str(S()).print()\n"
    )
    assert _printed(source, capsys) == "R!\nR! S!\nS!"


def test_a_str_up_the_hierarchy_still_wins_over_a_repr(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class T(Object):\n"
        "    def __str__(self):\n"
        '        return "T"\n'
        "class U(T):\n"
        "    def __repr__(self):\n"
        '        return "U!"\n'
        "U().print()\n"
        "U().repr().print()\n"
    )
    assert _printed(source, capsys) == "T\nU!"


def test_an_exception_with_only_a_repr_prints_its_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # `BaseException` writes its own `__str__`, which Python reads first.
    source = (
        "class E(Exception):\n"
        "    def __repr__(self):\n"
        '        return "E!"\n'
        'str(E("boom")).print()\n'
    )
    assert _printed(source, capsys) == "boom"


def test_a_declared_length_answers_the_len_message(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The quiet member of the family: the slot raised nothing and answered
    # nothing, because `len` is how POOP asks and nothing supplied it.
    source = (
        "class P(Object):\n"
        "    def __len__(self):\n"
        "        return 2\n"
        "P().len().print()\n"
    )
    assert _printed(source, capsys) == "2"


def test_a_class_that_defines_len_itself_keeps_it(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class P(Object):\n"
        "    def __len__(self):\n"
        "        return 2\n"
        "    def len(self):\n"
        "        return 99\n"
        "P().len().print()\n"
    )
    assert _printed(source, capsys) == "99"


def test_a_wrong_answer_is_refused_by_role_not_by_slot() -> None:
    # A message spelling `__str__` would name the construct
    # `no_dunder_attribute` bans — and CPython's sentence called `str` the
    # thing that is not a `str`.
    with pytest.raises(ExecutionError, match=r"P's text must be a str, got an int"):
        _run(
            "class P(Object):\n    def __str__(self):\n        return 5\nP().print()\n"
        )


def test_each_slot_names_what_it_wanted() -> None:
    with pytest.raises(ExecutionError, match=r"P's truth must be a bool, got a str"):
        _run(
            "class P(Object):\n"
            "    def __bool__(self):\n"
            '        return "yes"\n'
            "P().not_()\n"
        )
    with pytest.raises(ExecutionError, match=r"P's hash must be an int, got a str"):
        _run('class P(Object):\n    def __hash__(self):\n        return "h"\n{P()}\n')


# --- the slots CPython checks the answer of, beyond the first five ---
#
# `__format__` and `__index__` were as unsatisfiable as the five above, and a
# wrong iterator or a negative length was refused in CPython's words, naming
# the slot (`doc/adr/0084-format-and-index-join-the-adapted-protocol-slots.md`).

_SENDS_A_FORMAT = ['A().format("z")', '"{:z}".format(A())']


def _a_class(slot: str, body: str, parameters: str = "self") -> str:
    return f"class A(Object):\n    def {slot}({parameters}):\n        {body}\n"


def test_a_user_class_can_define_its_format(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _a_class("__format__", 'return "F" + spec.upper()', "self, spec")
        + 'A().format("z").print()\n'
        + '"{:ab}".format(A()).print()\n'
    )
    assert _printed(source, capsys) == "FZ\nFAB"


@pytest.mark.parametrize("send", _SENDS_A_FORMAT)
def test_a_format_that_is_not_a_str_is_refused_by_role(send: str) -> None:
    source = _a_class("__format__", "return 5", "self, spec") + send + "\n"
    refusal = r"^TypeError: A's format must be a str, got an int \("
    with pytest.raises(ExecutionError, match=refusal):
        _run(source)


@pytest.mark.parametrize("send", _SENDS_A_FORMAT)
def test_a_formats_own_failure_reaches_the_program(send: str) -> None:
    # `Object.format` answered `A takes no format spec` for any `TypeError`,
    # the method's own included.
    body = 'return TypeError.raise_("mine")'
    source = _a_class("__format__", body, "self, spec") + send + "\n"
    with pytest.raises(ExecutionError, match=r"^TypeError: mine \("):
        _run(source)


def test_a_class_without_a_format_keeps_its_refusal() -> None:
    refusal = "A takes no format spec — only a number, a string or bytes does"
    with pytest.raises(ExecutionError, match=f"^TypeError: {refusal}"):
        _run('class A(Object):\n    pass\nA().format("z")\n')


def test_a_user_class_can_define_its_index(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        _a_class("__index__", "return 2")
        + "range(A()).print()\n"
        + "[1, 2, 3].at(A()).print()\n"
        + '("ab" * A()).print()\n'
    )
    assert _printed(source, capsys) == "range(0, 2)\n3\nabab"


def test_a_boolean_index_answers_its_int_side(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # CPython deprecates an index that is a `bool`, so the int side is what
    # it is handed; the warning would be an error here.
    source = _a_class("__index__", "return True") + "[1, 2, 3].at(A()).print()\n"
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert _printed(source, capsys) == "2"


@pytest.mark.parametrize("send", ["range(A())", "[1, 2, 3].at(A())", '"ab" * A()'])
def test_an_index_that_is_not_an_int_is_refused_by_role(send: str) -> None:
    source = _a_class("__index__", 'return "x"') + send + "\n"
    refusal = r"^TypeError: A's index must be an int, got a str \("
    with pytest.raises(ExecutionError, match=refusal):
        _run(source)


def test_a_collection_answered_as_an_iterator_is_told_to_send_iter() -> None:
    source = _a_class("__iter__", "return [1, 2]") + "list(A())\n"
    refusal = "A's iteration must be an iterator, got a list — send it #iter"
    with pytest.raises(ExecutionError, match=f"^TypeError: {refusal} \\("):
        _run(source)


def test_a_value_answered_as_an_iterator_gets_no_hint() -> None:
    source = _a_class("__iter__", "return 5") + "list(A())\n"
    refusal = r"^TypeError: A's iteration must be an iterator, got an int \("
    with pytest.raises(ExecutionError, match=refusal):
        _run(source)


def test_an_iterator_passes(capsys: pytest.CaptureFixture[str]) -> None:
    source = _a_class("__iter__", "return [1, 2].iter()") + "list(A()).print()\n"
    assert _printed(source, capsys) == "1 2"


def test_an_object_can_be_its_own_iterator(capsys: pytest.CaptureFixture[str]) -> None:
    source = (
        "class A(Object):\n"
        "    def __iter__(self):\n"
        "        return self\n"
        "    def __next__(self):\n"
        "        return StopIteration.raise_()\n"
        "list(A()).len().print()\n"
    )
    assert _printed(source, capsys) == "0"


# --- A slot behind a refused builtin answers the message the refusal names ---
#
# `next(x)`, `x in c`, `c[k]`, `abs(x)`, `~x` and their kin are refused, and the
# refusal names a message. A program's class that wrote the slot answered
# none of them (`doc/adr/0287-a-program-s-protocol-methods-answer-the-messages-python-s-builtins-stand-for.md`).

_COUNTER = (
    "class C(Object):\n"
    "    def __init__(self):\n"
    "        self.i = 0\n"
    "    def __iter__(self):\n"
    "        return self\n"
    "    def __next__(self):\n"
    "        self.i = self.i + 1\n"
    "        (self.i > 3).if_true(lambda: StopIteration.raise_())\n"
    "        return self.i\n"
)


@pytest.mark.parametrize(
    ("method", "send", "printed"),
    [
        (("__contains__", "self, x", "return x == 1"), "A().includes(1)", "True"),
        (("__contains__", "self, x", "return x == 1"), "A().includes(2)", "False"),
        (("__getitem__", "self, k", "return k * 2"), "A().at(4)", "8"),
        (("__abs__", "self", "return 5"), "A().abs()", "5"),
        (("__round__", "self, n=None", "return n"), "A().round()", "None"),
        (("__round__", "self, n=None", "return n"), "A().round(None)", "None"),
        (("__round__", "self, n=None", "return n"), "A().round(2)", "2"),
        (
            ("__reversed__", "self", "return [2, 1].iter()"),
            "A().reversed().next()",
            "2",
        ),
        (("__divmod__", "self, o", "return (o, 0)"), "A().divmod(3)", "3 0"),
        (("__pow__", "self, e, m=None", "return (e, m)"), "A().pow(2)", "2 None"),
        (("__pow__", "self, e, m=None", "return (e, m)"), "A().pow(2, 5)", "2 5"),
        (("__pow__", "self, e, m=None", "return (e, m)"), "A().pow(2, None)", "2 None"),
        (("__invert__", "self", 'return "inv"'), "A().bit_invert()", "inv"),
    ],
)
def test_a_slot_answers_the_message_its_builtin_is_refused_for(
    method: tuple[str, str, str],
    send: str,
    printed: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    slot, parameters, body = method
    source = _a_class(slot, body, parameters) + f"{send}.print()\n"
    assert _printed(source, capsys) == printed


def test_a_setitem_slot_answers_at_put_with_the_receiver(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class G(Object):\n"
        "    def __init__(self):\n"
        "        self.d = {}\n"
        "    def __setitem__(self, k, v):\n"
        "        self.d.at_put(k, v)\n"
        "    def __getitem__(self, k):\n"
        "        return self.d.at(k)\n"
        'G().at_put("a", 1).at("a").print()\n'
    )
    assert _printed(source, capsys) == "1"


def test_an_iterator_the_program_wrote_answers_next(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _COUNTER + "c = C()\nc.next().print()\nc.next().print()\n"
    assert _printed(source, capsys) == "1\n2"


def test_next_answers_the_default_once_the_iterator_is_spent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        _a_class("__next__", "return StopIteration.raise_()") + "A().next(0).print()\n"
    )
    assert _printed(source, capsys) == "0"


def test_next_on_a_spent_iterator_raises_its_stop_iteration() -> None:
    source = _a_class("__next__", "return StopIteration.raise_()") + "A().next()\n"
    with pytest.raises(ExecutionError, match="StopIteration"):
        _run(source)


def test_iter_on_its_own_iterator_walks_with_the_collection_messages(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Python's `for` walked it; POOP walks with `do` and `map`, which the
    # program's class does not answer.
    source = _COUNTER + "C().iter().map(lambda x: x * 10).sorted().print()\n"
    assert _printed(source, capsys) == "10 20 30"


def test_iter_wraps_an_iterator_with_no_iter_of_its_own(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class N(Object):\n"
        "    def __init__(self):\n"
        "        self.i = 0\n"
        "    def __next__(self):\n"
        "        self.i = self.i + 1\n"
        "        (self.i > 2).if_true(lambda: StopIteration.raise_())\n"
        "        return self.i\n"
        "class H(Object):\n"
        "    def __iter__(self):\n"
        "        return N()\n"
        "H().iter().sum().print()\n"
        "H().iter().print()\n"
    )
    assert _printed(source, capsys) == "3\n<iterator>"


def test_iter_keeps_a_library_iterator_as_it_is(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = _a_class("__iter__", "return [1, 2].iter()") + "A().iter().print()\n"
    assert _printed(source, capsys) == "<list_iterator>"


def test_a_class_s_own_message_wins_over_the_slot_s(
    capsys: pytest.CaptureFixture[str],
) -> None:
    source = (
        "class A(Object):\n"
        "    def __contains__(self, x):\n"
        "        return True\n"
        "    def includes(self, x):\n"
        '        return "mine"\n'
        "A().includes(1).print()\n"
    )
    assert _printed(source, capsys) == "mine"


def test_a_negative_length_is_refused_by_role() -> None:
    source = _a_class("__len__", "return -1") + "A().len()\n"
    refusal = r"^ValueError: A's length must not be negative, got -1 \("
    with pytest.raises(ExecutionError, match=refusal):
        _run(source)


# --- CPython names a program's class as POOP names it ---
#
# CPython puts a class's module in front of its name unless the module is
# `builtins` or `__main__`, and spells the classes and methods it was defined
# in. The executor's marker is neither, so an unhashable object read
# `cannot use '__poop__.A' as a set element`
# (`doc/adr/0083-a-program-s-class-carries-main-once-built.md`).


def test_a_programs_class_is_built_under_main_with_its_bare_name() -> None:
    namespace: dict[str, object] = {
        "__module__": "__poop__",
        "__qualname__": "Outer.m.<locals>.P",
    }
    made = PoopMeta("P", (Object,), namespace)
    assert (made.__module__, made.__qualname__) == ("__main__", "P")


def test_a_library_class_keeps_the_names_it_was_written_with() -> None:
    namespace: dict[str, object] = {
        "__module__": "poop.types.somewhere",
        "__qualname__": "Outer.P",
    }
    made = PoopMeta("P", (Object,), namespace)
    assert (made.__module__, made.__qualname__) == ("poop.types.somewhere", "Outer.P")


_UNHASHABLE = "class A(Object):\n    def __eq__(self, other):\n        return True\n"


@pytest.mark.parametrize(
    ("send", "sentence"),
    [
        ("{A()}", "cannot use 'A' as a set element (unhashable type: 'A')"),
        ("{A(): 1}", "cannot use 'A' as a dict key (unhashable type: 'A')"),
    ],
)
def test_an_unhashable_object_is_named_without_a_module(
    send: str, sentence: str
) -> None:
    with pytest.raises(ExecutionError, match=re.escape(f"TypeError: {sentence} (")):
        _run(_UNHASHABLE + send + "\n")


def test_a_class_defined_in_a_method_is_named_without_its_path() -> None:
    source = (
        "class A(Object):\n"
        "    def m(self):\n"
        "        class B(Object):\n"
        "            def __eq__(self, other):\n"
        "                return True\n"
        "        return {B()}\n"
        "A().m()\n"
    )
    sentence = "cannot use 'B' as a set element (unhashable type: 'B')"
    with pytest.raises(ExecutionError, match=re.escape(f"TypeError: {sentence} (")):
        _run(source)


# --- the ladder has no rung that is not there ---
#
# An alias's one base is the wrapper it stands for, and both are cloaked under
# the builtin's name, so `int.superclass()` answered a class calling itself
# `int` — which `is_identical(int)` then denied.


def test_a_bare_builtin_name_climbs_straight_to_object() -> None:
    alias = IntTransformer.BINDINGS["_poop_int_cls"]
    assert alias.superclass().name() == Str("object")


def test_the_wrapper_and_its_alias_climb_alike() -> None:
    alias = ListTransformer.BINDINGS["_poop_list_cls"]
    assert alias.superclass() == List.superclass()


def test_a_subclass_of_a_builtin_still_sees_the_builtin() -> None:
    # The rung that *is* there: a program's own class descends from the name
    # it wrote, and `list` is what that name answers to.
    ns: dict[str, Any] = dict(DEFAULT_NAMESPACE)
    tree = Interpreter().transform_source(
        "class Stack(list):\n    pass\n"
        "parent = Stack.superclass().name()\n"
        "grandparent = Stack.superclass().superclass().name()\n"
    )
    exec(compile(tree, "<test>", "exec"), ns)  # noqa: S102
    assert ns["parent"] == Str("list")
    assert ns["grandparent"] == Str("object")


def test_the_root_still_answers_none() -> None:
    assert Object.superclass() is none


def test_a_class_refuses_an_instance_message_instead_of_binding_it() -> None:
    # `class_side` exists to remove exactly this failure, and removed it for
    # `Object`'s protocol only: the wrapper's own messages still answered
    # `str.upper() missing 1 required positional argument: 'self'` — naming
    # `self`, a receiver POOP never spells, and "positional argument", which
    # the wording sweep bans outright.
    text = DEFAULT_NAMESPACE["_poop_str_cls"]
    with pytest.raises(AttributeError) as info:
        text.upper()
    assert str(info.value) == (
        "str does not understand #upper — #upper asks an instance; send it to one"
    )


def test_a_user_classs_own_method_refuses_the_same_way() -> None:
    with pytest.raises(AttributeError, match=r"#speak asks an instance"):
        _Dog.speak()  # ty: ignore[missing-argument]


def test_the_class_side_still_answers_its_own_messages() -> None:
    assert _Dog.name() == Str("_Dog")
    assert _Dog.superclass() is _Animal
    assert _Dog().speak() == Str("woof")


def test_super_still_reaches_the_method_it_overrides() -> None:
    # `super()` does not resolve through the metaclass, so the refusal must
    # not reach it — the narrowness the guard was written for.
    class _Puppy(_Dog):
        __slots__ = ()

        def speak(self) -> Str:
            return super().speak() + Str("!")

    assert _Puppy().speak() == Str("woof!")


def test_a_staticmethod_is_not_refused() -> None:
    # `staticmethod.__get__` answers the *wrapped function*, so a static
    # method looks exactly like an instance method from the resolved value —
    # and `@staticmethod` is the shape `no_class_machinery` leaves open.
    class _Tool(Object):
        __slots__ = ()

        @staticmethod
        def build() -> Str:
            return Str("built")

        @classmethod
        def named(cls) -> Str:
            return Str("named")

    assert _Tool.build() == Str("built")
    assert _Tool.named() == Str("named")


def test_dir_lists_only_what_the_class_itself_answers() -> None:
    # The list used to merge two receivers' messages under a header claiming
    # one: `:methods str` said `str understands 90 messages` and 64 of them
    # answered a binding error.
    for key in ("_poop_str_cls", "_poop_list_cls", "_poop_dict_cls", "_poop_int_cls"):
        cls = DEFAULT_NAMESPACE[key]
        for name in cls.dir():
            getattr(cls, str(name._value))


def test_the_class_side_get_attr_answers_a_default_for_a_missing_name() -> None:
    # `getattr` itself is intercepted by the instance-side refusal now, so
    # `get_attr` reads past it and has to answer the missing case itself.
    assert _Dog.get_attr(Str("fly"), Str("none of them")) == Str("none of them")


def test_the_class_side_get_attr_refuses_a_missing_name_without_a_default() -> None:
    with pytest.raises(AttributeError, match=r"_Dog does not understand #fly"):
        _Dog.get_attr(Str("fly"))


def test_a_read_refusal_read_off_the_metaclass_answers_itself() -> None:
    # `__get__(None, metacls)` — the descriptor protocol's "accessed on the
    # class that owns me" case. Answering the descriptor keeps it inspectable
    # (`__dir__` reads `refuses` off it) instead of refusing at import time.
    descriptor = vars(PoopExcMeta)["args"]
    assert descriptor.__get__(None, PoopExcMeta) is descriptor
    assert descriptor.refuses is True


# `_reject_builtin` was called from `set_attr` and `del_attr` and
# from nowhere else, so the plain assignment — the undotted twin — walked past
# it. One intent, two spellings, and the refused one was the sanctioned one.
@pytest.mark.parametrize(
    "source",
    [
        "Object.shout = lambda self: 1",
        "object.shout = lambda self: 1",
        'str.upper = lambda self: "HACKED"',
        "int.foo = 5",
        "ValueError.foo = 5",
        "list.foo = 5",
    ],
)
def test_a_builtin_class_refuses_the_plain_assignment(source: str) -> None:
    with pytest.raises(PoopError, match="is a POOP builtin"):
        Interpreter().run_source(source + "\n")


def test_the_root_can_no_longer_be_extended_from_user_code() -> None:
    # The sharpest case: the root is reachable by name on purpose, so this used
    # to write on the real root and every object in the language answered
    # `#shout` from then on.
    with pytest.raises(PoopError, match="is a POOP builtin"):
        Interpreter().run_source("Object.shout = lambda self: 1\n(5).shout().print()\n")


def test_the_silently_ineffective_half_closes_too() -> None:
    # `str.upper = …` was *accepted* and did nothing: a bare builtin name binds
    # the alias, so the write stuck to `_poop_str_cls` and `"abc".upper()` was
    # unchanged. The reader was neither obeyed nor told why.
    with pytest.raises(PoopError, match="is a POOP builtin"):
        Interpreter().run_source(
            'str.upper = lambda self: "HACKED"\n"abc".upper().print()\n'
        )


def test_a_class_the_program_defined_still_takes_both_spellings() -> None:
    # `C.foo = 5` is how a class holds shared state; its `__module__` is not
    # `builtins`, which is the discriminator `_reject_builtin` already used.
    Interpreter().run_source(
        "class C(Object):\n"
        "    pass\n"
        "C.foo = 5\n"
        "C.foo.print()\n"
        'C.set_attr("greet", lambda self: "hi")\n'
        "C().greet().print()\n"
    )


@pytest.mark.parametrize(
    "source", ["Object.print = 5", "int.name = 5", "C.print = lambda self: 5"]
)
def test_a_class_side_message_keeps_its_own_wording(source: str) -> None:
    # "answered by every class" says something truer about `#print` than "is a
    # POOP builtin" does — including on a class the program defined, where
    # only a plain value is its own attribute (ADR 277).
    prelude = "class C(Object):\n    pass\n" if source.startswith("C.") else ""
    with pytest.raises(PoopError, match="answered by every class"):
        Interpreter().run_source(prelude + source + "\n")


# the class side refuses every binary operator under its own name


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("int | 5", "int does not understand #| with an int"),
        ("5 | int", "int does not understand #| with the class int"),
        # `type.__or__` builds a `typing.Union` here — a value for annotations
        # POOP does not write, and a naked native had it reached a program.
        ("int | str", "int does not understand #| with the class str"),
        (
            "ValueError | TypeError",
            "ValueError does not understand #| with the class TypeError",
        ),
        ("int + 1", "int does not understand #+ with an int"),
        ("[1] + list", "list does not understand #+ with the class list"),
        ('"ab" * str', "str does not understand #* with the class str"),
        ("int ** 2", "int does not understand #** with an int"),
        ("int < 5", "int does not understand #< with an int"),
        # No reflected slot for a comparison: `5 < int` reaches `__gt__` on
        # the class, as `int > 5` does, and the sentence spells that slot.
        ("5 < int", "int does not understand #> with an int"),
        (
            "class Foo(Object):\n    pass\nFoo | 1",
            "Foo does not understand #| with an int",
        ),
    ],
    ids=[
        "or",
        "reflected_or",
        "union",
        "exception_union",
        "add",
        "reflected_add",
        "reflected_mul",
        "pow",
        "lt",
        "reflected_lt",
        "user_class",
    ],
)
def test_a_class_side_operator_refuses_under_the_class_name(
    source: str, expected: str
) -> None:
    # `type` composed `unsupported operand type(s) for |: '_AliasMeta' and
    # 'int'`, naming the metaclass — a word no program can write.
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(source)
    assert info.value.message == f"TypeError: {expected}"


def test_class_side_equality_is_still_identity() -> None:
    assert (DEFAULT_NAMESPACE["_poop_int_cls"] == 5) is false
    assert bool(DEFAULT_NAMESPACE["_poop_int_cls"] != 5) is True


# --- the adapter wraps a program's classes and leaves the library's alone ---
#
# Every wrapper in `poop/types/` already answers a native from these slots,
# and the adapter used to find that out on every call. `_adapted` builds its
# wrapper as a function named `answer` under `functools.wraps`, which copies
# the slot's `__name__` but not its code — so the code object's own name is
# what tells the two apart. (`__wrapped__` would not: `reprlib.recursive_repr`
# sets it on the four cycle-guarded `__str__`s too.)


def _adapter_built(slot: object) -> bool:
    # `__hash__ = None` is a slot too, on the unhashable wrappers.
    code = getattr(slot, "__code__", None)
    return code is not None and code.co_name == "answer"


# No wrapper writes `__format__`: each is formatted through its payload, by
# `Object.format`. None writes `__length_hint__` either, which
# only a program's class declares (ADR 281). Named here
# so the sweep below is known to be empty for them, and fails if that stops
# being true for any other slot.
_NO_WRAPPER_DECLARES = {"__format__", "__length_hint__"}


@pytest.mark.parametrize("slot", sorted(_PROTOCOL_SLOTS))
def test_a_library_wrappers_slot_is_the_function_written_in_its_module(
    slot: str,
) -> None:
    owners = [cls for cls in _classes() if slot in vars(cls)]
    assert bool(owners) == (slot not in _NO_WRAPPER_DECLARES), slot
    for cls in owners:
        assert not _adapter_built(vars(cls)[slot]), cls.__name__


@pytest.mark.parametrize("slot", sorted(_PROTOCOL_SLOTS))
def test_a_programs_slot_is_adapted(slot: str) -> None:
    namespace: dict[str, object] = {"__module__": "__poop__", slot: lambda self: none}
    made = PoopMeta("P", (Object,), namespace)
    assert _adapter_built(vars(made)[slot])


# The class side's `get_attr` takes one optional default too: `*default`
# answered the first of several and ignored the rest in silence.


def test_a_class_get_attr_refuses_two_defaults() -> None:
    alias = IntTransformer.BINDINGS["_poop_int_cls"]
    with pytest.raises(TypeError) as info:
        alias.get_attr(Str("nope"), Int(1), Int(2))
    # Named after the class, as CPython's `int.mro(1)` is: the class-side
    # function is shared by every class and was cloaked to the bare name.
    assert str(info.value) == (
        "int.get_attr() takes from 2 to 3 positional arguments but 4 were given"
    )


# Class-side `del_attr`, `format` and `print`, worded as the instance side.

_A = "class A:\n    pass\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ('A.del_attr("nope")', "AttributeError: A has no attribute 'nope' to remove"),
        (
            'A.del_attr("name")',
            "AttributeError: #name is answered by every class — it cannot be rebound",
        ),
        (
            'A.del_attr("print")',
            "AttributeError: #print is answered by every class — it cannot be rebound",
        ),
        ("A.format(5)", "TypeError: #format expects a str, got an int"),
        ("A.print(end=5)", "TypeError: #print's end must be a str, got an int"),
    ],
    ids=["absent", "class_side_name", "class_side_print", "format_spec", "print_end"],
)
def test_class_side_refusals_are_worded(source: str, expected: str) -> None:
    # `del_attr("nope")` answered `type object 'A' has no attribute 'nope'`,
    # `del_attr("name")` the bare slot name `__delete__`, `format(5)` the
    # call `format() argument 2 must be str, not int`, and `print(end=5)`
    # `end must be None or a string, not int`.
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(_A + source)
    assert info.value.message == expected


def test_class_side_format_refuses_an_unknown_code_in_poops_words() -> None:
    # CPython's `Unknown format code 'd' for object of type 'str'`, reworded
    # by `_template_refusal` as the instance side's `format` rewords it.
    with pytest.raises(ExecutionError) as info:
        Interpreter().run_source(_A + 'A.format("d")')
    assert info.value.message == "ValueError: a str cannot be formatted with 'd'"
