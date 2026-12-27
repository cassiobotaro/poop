import builtins
from dataclasses import FrozenInstanceError
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast

from poop.types._attr_guard import _checked_name
from poop.types._cloak import cloak
from poop.types._message import cannot_be_hashed, holds_no_state, is_computed
from poop.types._print import print_target
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._selectors import explain, is_dunder, is_message
from poop.types._sentinel import MISSING
from poop.types._unequal import unequal, written_by_program
from poop.types.meta import PoopMeta, _own_entry

# circular: every module below imports `Object` (or `PoopMeta`, which this
# module imports eagerly) at class-definition time, so none can be imported
# eagerly here. A lazy import resolves on first use, inside a method body,
# when both sides exist; after that the name is a plain global.
lazy from poop.types import mirrors
lazy from poop.types._argument import a_block, a_text, fits, text_like
lazy from poop.types._copying import deep
lazy from poop.types._template_field import as_field
lazy from poop.types._unwrap import _is_absent, _unwrap_bool
lazy from poop.types.block import _as_block
lazy from poop.types.boolean import false, to_boolean, true
lazy from poop.types.exceptions import PoopExcMeta
lazy from poop.types.int import Int
lazy from poop.types.list import List
lazy from poop.types.none import none
lazy from poop.types.string import Str, _template_refusal

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple


class MessageNotUnderstood(AttributeError):
    """Smalltalk's answer to an unknown selector.

    Inherits `AttributeError` on purpose, ironic as that is for the error that
    exists to stop speaking Python: `hasattr` and three-argument `getattr`
    swallow that and nothing else. A plainer base would break `Object.has_attr`
    and `get_attr(name, default)` — POOP's own sanctioned substitute for the
    banned `getattr` — turning a question into a crash.
    """


def _holds_no_state(receiver: object) -> Exception:
    """The refusal for attaching state to a value, for `set_attr` and `del_attr`.

    The plain assignment (`"abc".x = 5`) answers the same sentence through
    `poop_message`, which rewords the native `no __dict__` report where the
    executor and `Error.message()` read. A `__setattr__` on `Object` could
    do it too, but would run on every object construction in the language.
    """
    return mirrors.AttributeError(holds_no_state(type(receiver).__name__))


def remove_attribute(receiver: object, name: str) -> None:
    """Remove `name` from `receiver`, refusing in POOP's words.

    What `del_attr` and the statement `del obj.name` both run (ADR 261). It
    lives here rather than in an `Object.__delattr__`: defining one gives every
    instance a Python-level attribute slot, which would slow every assignment
    in the language and change CPython's own refusals for them.

    Three failures, three sentences. A property with no deleter computes the
    name; an object that *can* hold state simply does not hold this name; one
    that cannot is a value, and CPython says so by naming `no __dict__`, the
    dunder `_reject_dunder` will not even let a program spell. A class words
    its own refusals in `PoopMeta.__delattr__`, and a frozen dataclass's is the
    class a program catches, so both pass as they are.
    """
    try:
        builtins.delattr(receiver, name)
    except FrozenInstanceError:
        raise
    except AttributeError as exc:
        reraise_programs_own(exc)
        # A mirror is already POOP's sentence; a native one is matched by
        # `isinstance` against its mirror too, so the test is on the class.
        if isinstance(receiver, type) or isinstance(type(exc), PoopExcMeta):
            raise
        owner = type(receiver)
        if isinstance(_own_entry(owner, name), property):
            raise mirrors.AttributeError(
                f"{owner.__name__} computes #{name} — it cannot be deleted"
            ) from None
        if builtins.hasattr(receiver, "__dict__"):
            raise mirrors.AttributeError(
                f"{owner.__name__} has no attribute {name!r} to remove"
            ) from None
        raise _holds_no_state(receiver) from None


# How the two paired null tests are spelt in their refusals.
_PAIR = "lambda: …, lambda value: …"
_PAIR_SWAPPED = "lambda value: …, lambda: …"


def _refuses_what_it_lacks(receiver: Object) -> bool:
    """Whether a name `receiver` lacks is refused by `Object`'s own words.

    Not one whose class, or who itself, answers `does_not_understand`: a proxy
    has every name it is asked for.
    """
    cls = type(receiver)
    return (
        _own_entry(cls, "does_not_understand") is vars(Object)["does_not_understand"]
        and _own_entry(cls, "__getattr__") is vars(Object)["__getattr__"]
        and "does_not_understand" not in getattr(receiver, "__dict__", ())
    )


def _attribute_or(receiver: Object, name: str, default: object) -> object:
    """`receiver.name`, or `default` when it has none.

    The builtin asks `__getattr__`, whose refusal looks through every message
    for a near miss: a sentence nobody reads here, and most of what the
    question costs.
    """
    kind: Any = type(receiver)
    try:
        return kind.__getattribute__(receiver, name)
    except AttributeError:
        if _refuses_what_it_lacks(receiver):
            return default
    try:
        return cast("Any", receiver).__getattr__(name)
    except AttributeError:
        return default


class Object(metaclass=PoopMeta):
    __slots__ = ()

    # What the comparison mixins ask of any operand, answered here for one of
    # no kind they know: a name an object lacks costs a whole refusal to miss.
    _compares: ClassVar[bool] = False
    _eq_group: ClassVar[str | None] = None
    _order_group: ClassVar[str | None] = None

    def __init_subclass__(cls, *, name: str | None = None, **kwargs: object) -> None:
        """Cloak a wrapper under the builtin name it answers to.

        The cloak is part of a class's declaration — the name it answers to —
        so it is a class keyword: `class Int(_NumericCompareMixin, Object, name="int")`,
        not a statement after the class that every new wrapper could forget. A class a
        program defines passes no keyword and keeps its own name. `cloak` stays a
        function for the classes built by hand — `builtin_alias` and the exception
        mirrors.
        """
        super().__init_subclass__(**kwargs)
        if name is not None:
            cloak(cls, name)

    def __deepcopy__(self, memo: dict[int, Any]) -> object:
        return deep(self, memo)

    def class_(self) -> type[Self]:
        """Smalltalk's `x class` — the class object itself, not its name."""
        return type(self)

    if not TYPE_CHECKING:
        # Hidden from the type checker deliberately. A visible __getattr__
        # answers Any for every name, so `xs.frobnicate()` would type-check on
        # every POOP object and `ty` would stop catching typos across the whole
        # codebase. Statically an unknown message is still an error; this hook
        # changes what happens when one is sent, not what is knowable before.
        def __getattr__(self, name: str) -> Any:  # noqa: ANN401 — hidden from ty, see above
            # Dunders never reach the hook. Python probes objects for
            # `__copy__`, `__getstate__`, `__deepcopy__` and friends, and a
            # proxy overriding does_not_understand would answer those probes
            # as if a user had sent them — the classic proxy bug.
            #
            # The native class stays here, against the MIRRORS rule: this is
            # Python's attribute protocol answering Python's own probe, never
            # a diagnostic a program reads. It also runs while `exceptions` is
            # still importing — the mirrors are built on `Object` — so the
            # table it would consult may not hold this name yet.
            if is_dunder(name):
                raise AttributeError(name)
            # A `Str`, not the raw name CPython handed over: the hook is the
            # one documented place a program receives a selector, so it
            # answers in POOP's terms.
            return self.does_not_understand(Str(name))

    def does_not_understand(self, name: Str) -> object:
        """Smalltalk's `doesNotUnderstand:` — the hook for an unknown message.

        Override to answer the message rather than refuse it. A proxy answers a
        callable, which is also the only way to reach the arguments: attribute
        lookup runs before the call, so nothing here has seen them yet.
        """
        raw = str(name)
        raise MessageNotUnderstood(explain(self, raw), name=raw, obj=self)

    def if_none(self, block: Callable[[], object] | MISSING = MISSING) -> Object:
        # Guarded on the receiver that does *not* run it, so whether a wrong
        # argument is reported never depends on the value in hand:
        # `(5).if_none(5)` is refused as `None.if_none(5)` is.
        a_block(block, "if_none", param="")
        return self

    def if_not_none[T](self, block: Callable[[Object], T] | MISSING = MISSING) -> T:
        return a_block(block, "if_not_none", param="value")(self)

    # Smalltalk's `ifNil:ifNotNil:`, the paired form `Boolean` already has as
    # `if_true_if_false`. Not expressible by chaining: `x.if_not_none(…)
    # .if_none(…)` sends the second message to the first block's *answer*, so
    # a present value whose block legitimately answers `none` would run the
    # absent branch too. Both blocks are checked on every receiver, for the reason
    # `if_none` gives.
    def if_none_if_not_none[T](
        self,
        none_block: Callable[[], object] | MISSING = MISSING,
        present_block: Callable[[Object], T] | MISSING = MISSING,
    ) -> T:
        a_block(none_block, "if_none_if_not_none", spelt=_PAIR)
        return a_block(present_block, "if_none_if_not_none", spelt=_PAIR)(self)

    def if_not_none_if_none[T](
        self,
        present_block: Callable[[Object], T] | MISSING = MISSING,
        none_block: Callable[[], object] | MISSING = MISSING,
    ) -> T:
        a_block(none_block, "if_not_none_if_none", spelt=_PAIR_SWAPPED)
        return a_block(present_block, "if_not_none_if_none", spelt=_PAIR_SWAPPED)(self)

    def is_none(self) -> Boolean:
        return false

    def not_none(self) -> Boolean:
        return true

    def is_identical(self, other: Object) -> Boolean:
        return to_boolean(self is other)

    def not_identical(self, other: Object) -> Boolean:
        return to_boolean(self is not other)

    def not_(self) -> Boolean:
        return to_boolean(not bool(self))

    def assert_(self, message: Str | NoneClass | None = None) -> Self:
        if bool(self):
            return self
        if _is_absent(message):
            raise mirrors.AssertionError
        # `assert x, msg` takes any object as the message in CPython, so an
        # unwrappable one goes through raw rather than leaking #_value.
        raise mirrors.AssertionError(_faithful(message))

    def class_name(self) -> Str:
        # `x class name` in Smalltalk: the name is the class's to answer, not
        # a fact the instance knows about itself. Read past the `name` message,
        # which a class with a `name` of its own answers with that one.
        return Str(type(self).__name__)

    def hash(self) -> Int:
        try:
            return Int(hash(self))
        except TypeError as exc:
            # The substitute `no_hash` names answers what `{[1]}` and `{}.at_put([1],
            # 2)` answer for the same condition one level in, not CPython's bare
            # sentence. Unmatched text passes through, on the rule `_message`'s module
            # docstring sets for every rewrite here.
            reraise_programs_own(exc)
            reworded = cannot_be_hashed(exc)
            if reworded is None:
                raise
            raise mirrors.TypeError(reworded) from None

    def callable(self) -> Boolean:
        return to_boolean(builtins.callable(self))

    def is_instance(self, type_: type | Tuple) -> Boolean:
        return to_boolean(
            fits(type_, "is_instance", lambda kind: isinstance(self, kind))
        )

    @classmethod
    def is_subclass(cls, other: type | Tuple) -> Boolean:
        return to_boolean(
            fits(other, "is_subclass", lambda kind: issubclass(cls, kind))
        )

    def repr(self) -> Str:
        return Str(builtins.repr(self))

    def ascii(self) -> Str:
        return Str(builtins.ascii(self))

    def dir(self) -> List:
        # Filter every `_`-prefixed name — dunders (banned by
        # no_dunder_attribute) and privates, including the mangled `_poop_*`
        # bindings — so the introspection substitute never surfaces what the
        # encapsulation rules hide. `is_message` is the one copy of that rule,
        # shared with `:methods`, the near-miss hint and the REPL's completer.
        return List(*(Str(name) for name in builtins.dir(self) if is_message(name)))

    def format(self, spec: Str | NoneClass | None = None) -> Str:
        # A non-`Str` spec is refused here: left to the builtin, it answers
        # `format() argument 2 must be str, not int` — the builtin `no_format`
        # bans, spelt as the call this message replaces.
        spec_value = (
            "" if _is_absent(spec) else text_like(spec, "format", "a str", (str,))
        )
        # What a template makes of the same value, a program's `__str__` and
        # `__format__` included.
        target = as_field(self)
        try:
            return Str(builtins.format(target, spec_value))
        except ValueError as exc:
            # `no_format` bans `format(x, spec)` and names `x.format(spec)`, so
            # the message spelling answers what the template spelling does —
            # `a float cannot be formatted with 'd'`, not CPython's `Unknown
            # format code 'd' for object of type 'float'`: one failure, one
            # vocabulary, whichever spelling the reader used.
            # `_template_refusal` is receiver-independent — it reads the class
            # name out of CPython's text — so both spellings compose the same
            # sentence.
            reraise_programs_own(exc)
            raise _template_refusal(exc) from None
        except TypeError as exc:
            # A receiver with no `_value` falls through to
            # `object.__format__`, which refuses every non-empty spec by
            # naming the dunder: `unsupported format string passed to
            # list.__format__`. CPython refuses these too — only the sentence
            # is POOP's to write. `_template_refusal` rewords that sentence
            # alone, so a refusal raised by a class's own format is not
            # replaced with it.
            reraise_programs_own(exc)
            raise _template_refusal(exc) from None

    def get_attr(self, name: Str, default: object = MISSING) -> object:
        # Guarded before the default is consulted: a forbidden name is refused,
        # not quietly answered with a fallback. One optional default, as
        # `getattr` takes one: `*default` would forward a third argument to
        # the builtin, which refuses it in its own words (`getattr expected at
        # most 3 arguments, got 4`), naming the call `no_getattr` bans.
        raw = _checked_name(name)
        if default is MISSING:
            return _as_block(builtins.getattr(self, raw))
        return _as_block(_attribute_or(self, raw, default))

    def has_attr(self, symbol: Str) -> Boolean:
        found = _attribute_or(self, _checked_name(symbol), MISSING)
        return to_boolean(found is not MISSING)

    def set_attr(self, name: Str, value: object) -> NoneClass:
        # Outside the `try`: `_checked_name`'s own refusals are AttributeErrors
        # too, and each already carries the sentence it wants to be read by.
        raw = _checked_name(name)
        try:
            builtins.setattr(self, raw, value)
        except FrozenInstanceError:
            # A frozen dataclass's own refusal, `cannot assign to field 'x'`,
            # already names the field and is the class a program catches.
            raise
        except AttributeError as exc:
            # Two failures, two sentences, composed here as `del_attr`
            # composes its own, since `Object` defines no `__setattr__` to
            # reword them. A property refuses the assignment on any object;
            # otherwise the receiver is a value, which declares `__slots__`
            # and holds no attached state.
            reraise_programs_own(exc)
            if isinstance(_own_entry(type(self), raw), property):
                raise mirrors.AttributeError(
                    is_computed(type(self).__name__, raw)
                ) from None
            raise _holds_no_state(self) from None
        return none

    def del_attr(self, name: Str) -> NoneClass:
        # The name is checked here, as in `set_attr`: `_checked_name`'s own
        # refusals are AttributeErrors too and already carry their sentence.
        remove_attribute(self, _checked_name(name))
        return none

    def print(
        self,
        *,
        end: Str | NoneClass | None = None,
        file: object = None,
        flush: Boolean | NoneClass | None = None,
    ) -> NoneClass:
        end_value = a_text(end, "print", "end", "\n")
        flush_value = _unwrap_bool(flush, False)
        builtins.print(
            str(self), end=end_value, file=print_target(file), flush=flush_value
        )
        return none

    def __str__(self) -> str:
        # Not `self.class_name()`: a program's field may take the name.
        return f"<{type(self).__name__}>"

    def __repr__(self) -> str:
        return str(self)

    def __eq__(self, other: object) -> Boolean:
        return true if self is other else unequal(other)

    def __ne__(self, other: object) -> Boolean:
        # The one `__ne__`: a POOP `==` answers a `Boolean`, so Python's
        # derived `__ne__` (a raw `bool`) cannot be used — but every rule for
        # equality lives in an `__eq__`, and restating each one here with the
        # answer flipped would mean keeping two copies in step by hand. A
        # `!=` the other operand's class wrote is asked first where this one
        # wrote no `==` of its own, as Python asks it (ADR 296).
        if (
            self is not other
            and written_by_program(other, "__ne__")
            and not written_by_program(self, "__eq__")
        ):
            return cast("Boolean", NotImplemented)
        return to_boolean(not bool(self == other))

    def __hash__(self) -> int:
        # Python's own identity hash, not `id(self)`. Defining __eq__ clears
        # __hash__, so this has to exist for Dict and Set to key on a plain
        # object at all — but answering the address exactly would make
        # `x.hash()` print the raw pointer POOP otherwise never admits exists,
        # an `id` under another name
        # (`doc/adr/0020-no-id-identity-is-a-question.md`).
        return object.__hash__(self)


cloak(Object, "object")
