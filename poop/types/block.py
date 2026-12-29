from annotationlib import Format
from functools import partial
from inspect import Parameter, signature
from typing import TYPE_CHECKING, Never, Self, cast

from poop.types import mirrors
from poop.types._argument import a_block
from poop.types._message import article
from poop.types._raised import reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._unequal import unequal
from poop.types.boolean import to_boolean
from poop.types.meta import PoopMeta
from poop.types.none import none
from poop.types.object import Object
from poop.types.tuple import Tuple

# circular: error imports block, and exceptions imports object, which block
# imports. Read only when a failing call is being reworded.
lazy from poop.types.error import Error
lazy from poop.types.exceptions import poop_class_of

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from types import MethodType

    from poop.types._cloak import Renamable
    from poop.types.boolean import Boolean
    from poop.types.none import NoneClass
    from poop.types.string import Str


def _count(n: int) -> str:
    return f"{n} argument" if n == 1 else f"{n} arguments"


def _require_block(value: object, role: str, hint: str) -> Callable[..., object]:
    """`value`, or a refusal naming the argument rather than the call.

    Checked at the boundary, where the argument has a name, instead of at the
    deferred call, where CPython answers `'int' object is not callable` — true
    of every POOP object, and silent about what was expected. `With` is the
    one worth optimizing for: it takes a block that *answers* a manager, and
    passing the manager itself is the obvious first attempt.

    The same argument already settled for `With`: resolve what you need
    before running anything, so the failure lands where the mistake was
    written rather than after a deferred block has had side effects.
    """
    if not callable(value):
        raise mirrors.TypeError(
            f"{role} must be a block, got {article(type(value).__name__)} — {hint}"
        )
    return value


def _as_block(value: object) -> object:
    """A raw Python callable answered by `get_attr`, wrapped as a `Block`.

    An attribute holding state already answers a POOP object; one holding a
    *method* would answer CPython's bound method, which understands no
    message, so `"abc".get_attr("upper").print()` would raise Python's own
    `AttributeError` instead of `does not understand #print`. `Block` is what
    every lambda is already wrapped in, so a method fetched by name reads back
    as the same kind of object a block literal does, callable included.

    A POOP class is left alone: it is callable, but it is already an object
    with its own protocol.
    """
    if callable(value) and not isinstance(value, (Object, type)):
        return Block(value)
    return value


# The parameter kinds a positional argument and a keyword argument can fill.
_POSITIONAL = frozenset({Parameter.POSITIONAL_ONLY, Parameter.POSITIONAL_OR_KEYWORD})
_BY_KEYWORD = frozenset({Parameter.POSITIONAL_OR_KEYWORD, Parameter.KEYWORD_ONLY})


class Block[**P, R](Object, name="block"):
    """A lambda as an object: callable exactly as the function it wraps.

    Generic over the function's parameters and answer, so a block built over
    `lambda x: x.len()` is a `Block[[Str], Int]` to the checker and calls as
    one. A method read off an object is a `_MethodBlock`, below.
    """

    __slots__ = (
        "__weakref__",
        "_fn",
    )

    def __init__(self, fn: Callable[P, R]) -> None:
        self._fn = fn

    def __call__(self, /, *args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return self._fn(*args, **kwargs)
        except TypeError as exc:
            # Which TypeError is this? A signature mismatch is raised by the
            # call machinery *before* the block runs, so its traceback stops
            # at this frame; one raised by the body has the block's own frame
            # below. Only the first is the block's to reword — the second
            # belongs to whatever the body was doing.
            traceback = exc.__traceback__
            if traceback is None or traceback.tb_next is not None:
                raise
            parts = self._spread(args, kwargs)
            if parts is None:
                self._refuse(args, kwargs)
        # Outside the `except`: an exception the body raises would otherwise
        # carry the binding failure as its `__context__`, and the report would
        # show it as a link of the chain.
        return cast("Callable[..., R]", self._fn)(*parts)

    def _spread(
        self, args: tuple[object, ...], kwargs: Mapping[str, object]
    ) -> tuple[object, ...] | None:
        """The elements of a lone tuple argument the block's parameters ask for.

        `d.items().do(lambda k, v: …)`: Python takes a pair apart in the `for`
        target, which POOP bans, and a lambda cannot take apart its parameter
        (`doc/adr/0091-a-block-of-n-parameters-receives-the-elements-of-one-n-tuple.md`).
        Asked only after the call with the tuple failed to bind, so a block
        that can take one argument still receives the tuple.
        """
        if kwargs or len(args) != 1 or not isinstance(args[0], Tuple):
            return None
        parts = tuple(args[0])
        accepted = self._accepted()
        if len(parts) < 2 or accepted is None:
            return None
        fewest, most = accepted
        if len(parts) < fewest or (most is not None and len(parts) > most):
            return None
        if self._keyword_message(parts, {}) is not None:
            return None
        return parts

    def _refuse(self, args: tuple[object, ...], kwargs: Mapping[str, object]) -> Never:
        """The binding failure of `args` and `kwargs`, in POOP's words."""
        # `from None` on purpose: CPython's wording is the leak. It says
        # `<lambda>()` — the Python name of an object POOP cloaks and
        # prints as a block — and `positional argument`,
        # a calling convention a block does not have.
        #
        # The two failures are separated before rewording. Folding them
        # together — `len(args) + len(kwargs)` — would report a keyword
        # the block cannot take as a *count* mismatch whose count matches,
        # so `.do(item=x)` would answer `block expects 1 argument, got 1`.
        # The count message sees `len(args)` alone, which makes that
        # sentence unrepresentable.
        keyword_fault = self._keyword_message(args, kwargs)
        if keyword_fault is not None:
            raise mirrors.TypeError(keyword_fault) from None
        raise mirrors.TypeError(self._arity_message(len(args))) from None

    def __get__(
        self, instance: object, owner: type | None = None
    ) -> Self | Block[..., R]:
        """A block found on a *class* binds to the receiver, as a method does.

        `set_attr` on a class is sanctioned — it is refused only for POOP's
        own builtins, precisely so a program can extend the classes it
        defines — and what a reader reaches for it with is a method:
        `C.set_attr("greet", lambda self: "hi")` then `C().greet()` answers
        `"hi"`. Handed back untouched, the block would never receive the
        receiver and would answer `block expects 1 argument, got 0`, telling
        the reader who wrote a one-argument block that it got none.

        Defining only `__get__` makes this a *non-data* descriptor, which is
        exactly Python's own split and needs no special case: consulted for a
        class attribute, skipped for one found in the instance's `__dict__`.
        So a `Block` held as *state* (`self.callback = lambda: …`) still reads
        back as itself.

        Answers `self` when read off the class (`C.greet`), as a function does.

        The receiver is bound onto *this block*, not onto `_fn`: a wrong-arity
        call then fails inside `__call__` above and is worded from the block
        the program actually wrote (`block expects 0 arguments, got 1` for a
        zero-argument block installed on a class, which is the mistake Python
        reports too). Binding `_fn` directly would hide that: `signature`
        refuses an over-bound `partial`, so `_accepted` would answer nothing and
        the refusal would degrade to `block does not accept 0 arguments`, about
        a call that passed none.
        """
        if instance is None:
            return self
        # The receiver is the block's first argument — that is what `__get__`
        # means — and the cast says so where `P` cannot name one positional.
        return Block(partial(cast("Callable[..., R]", self), instance))

    def _params(self) -> list[Parameter] | None:
        """The block's parameters, or `None` when CPython cannot introspect it.

        A handful of CPython's own builtins carry no signature, and `get_attr`
        can hand one to `_as_block`.

        `FORWARDREF` because, since PEP 649 (Python 3.14), `signature`
        evaluates the callee's annotations, and `poop/types/` declares most of
        its own under `TYPE_CHECKING` — so with the default format a block made
        from a wrapper's classmethod (`int.get_attr("from_bytes")`) would leak
        `NameError: name 'Bytes' is not defined` from the arity check in place
        of the arity sentence. Only `kind`, `default` and `name` are read here,
        never the annotation, and a forward reference costs nothing.
        """
        try:
            return list(
                signature(
                    self._fn, annotation_format=Format.FORWARDREF
                ).parameters.values()
            )
        except TypeError, ValueError:
            return None

    def _accepted(self) -> tuple[int, int | None] | None:
        """How many arguments the block takes: (fewest, most), `None` unbounded.

        Answers `None` when `_params` cannot read the signature.
        """
        params = self._params()
        if params is None:
            return None
        positional = [param for param in params if param.kind in _POSITIONAL]
        required = sum(1 for param in positional if param.default is Parameter.empty)
        variadic = any(param.kind is Parameter.VAR_POSITIONAL for param in params)
        return required, None if variadic else len(positional)

    def _keyword_message(
        self, args: tuple[object, ...], kwargs: Mapping[str, object]
    ) -> str | None:
        """The refusal for a *keyword* failure, or `None` if the count is at fault.

        Each keyword mistake gets a sentence naming its fault:

            (lambda x: x)(nope=1)    # block does not take a keyword argument 'nope'
            (lambda x: x)(1, x=2)    # block already got 'x' as a positional argument
            (lambda x, *, k: x)(1)   # block needs a keyword argument 'k'

        Counted as `len(args) + len(kwargs)`, all three would read `block
        expects 1 argument, got 1`: two equal numbers and a refusal anyway,
        naming none of the faults. CPython names all three (`got an unexpected
        keyword argument 'nope'`, `got multiple values for argument 'x'`,
        `missing 1 required keyword-only argument: 'k'`), which POOP rewords —
        `<lambda>` and "positional argument" are both banned by the wording
        sweep — without collapsing them into one number.

        Answers `None` when the signature cannot be read, which is the case
        `_accepted` degrades on too, and when nothing about the keywords is
        wrong — leaving `_arity_message` the positional count alone, which makes
        `expects 1, got 1` unrepresentable.
        """
        params = self._params()
        if params is None:
            return None
        takes_any = any(param.kind is Parameter.VAR_KEYWORD for param in params)
        by_keyword = [param for param in params if param.kind in _BY_KEYWORD]
        accepted = {param.name for param in by_keyword}
        if not takes_any:
            unexpected = next((name for name in kwargs if name not in accepted), None)
            if unexpected is not None:
                return f"block does not take a keyword argument {unexpected!r}"
        # A name filled positionally *and* by keyword. Only the parameters the
        # positional arguments actually reached can collide.
        positional = [param.name for param in params if param.kind in _POSITIONAL][
            : len(args)
        ]
        duplicate = next((name for name in positional if name in kwargs), None)
        if duplicate is not None:
            return f"block already got {duplicate!r} as a positional argument"
        missing = next(
            (
                param.name
                for param in params
                if param.kind is Parameter.KEYWORD_ONLY
                and param.default is Parameter.empty
                and param.name not in kwargs
            ),
            None,
        )
        if missing is not None:
            return f"block needs a keyword argument {missing!r}"
        return None

    def _arity_message(self, given: int) -> str:
        accepted = self._accepted()
        if accepted is None:
            return f"block does not accept {_count(given)}"
        fewest, most = accepted
        if most is None:
            expected = f"at least {_count(fewest)}"
        elif fewest == most:
            expected = _count(fewest)
        else:
            expected = f"{fewest} to {_count(most)}"
        return f"block expects {expected}, got {given}"

    def while_true(self, body: Callable[[], object] | MISSING = MISSING) -> NoneClass:
        # Through `self()`, not `self._fn()`: a condition block of the wrong
        # arity would otherwise answer CPython's wording from here.
        run = a_block(body, "while_true", param="")
        while bool(self()):
            run()
        return none

    def while_false(self, body: Callable[[], object] | MISSING = MISSING) -> NoneClass:
        run = a_block(body, "while_false", param="")
        while not bool(self()):
            run()
        return none

    def __str__(self) -> str:
        return "<block>"


def _is_wrapper(cls: type) -> bool:
    """Whether `cls` is a builtin's wrapper, rather than a mixin or a program's class.

    The test `_wrapper_classes` in the wording sweep applies: a wrapper is a
    `PoopMeta` class cloaked into `builtins`. A shared mixin is no `PoopMeta`
    class, and a program's class lives in its own module.
    """
    return isinstance(cls, PoopMeta) and cls.__module__ == "builtins"


def _cpython_name(method: Renamable, read_off: type | None) -> str:
    """The `<class>.<message>` CPython would name for a call to `method`.

    CPython names the class that *defines* the method: `object` for one
    inherited from `object`, `list` for `class Stack(list)`'s `append`,
    `bytearray` and `frozendict` for their own, and the class a class-side
    method was read off (`int.mro()`). The cloak freezes the definer's name,
    which is right only where POOP's definer is one CPython would name — a
    shared mixin is cloaked as `object`, `ByteArray` reuses `Bytes`'s
    functions and `FrozenDict` `Dict`'s, and a class-side function is shared
    by every class. So the name is chosen here, with the receiver in hand.

    A `staticmethod`'s function has no receiver; `read_off` is the class the
    `message` descriptor read it through, and stands in for one, so
    `bytearray.maketrans` names `bytearray` although `Bytes` defines it.
    """
    qualname = method.__qualname__
    name = method.__name__
    receiver = getattr(method, "__self__", None)
    if receiver is None:
        if read_off is None:
            return qualname
        mro = read_off.__mro__
    elif isinstance(receiver, type):
        return f"{receiver.__name__}.{name}"
    else:
        mro = type(receiver).__mro__
    owner = next((cls for cls in mro if name in vars(cls)), None)
    # The root's own messages already name `object`, as CPython does for a
    # method inherited from it; compared by identity, since the mixins are
    # cloaked with the same name. A program's own class names itself.
    if (
        owner is None
        or owner is Object
        or (isinstance(owner, PoopMeta) and not _is_wrapper(owner))
    ):
        return qualname
    # A caught error is cloaked as `object` and answers to its exception's
    # class (`e.class_name()` is `ValueError`), so that is the class to name.
    if isinstance(receiver, Error):
        return f"{poop_class_of(receiver._exception).__name__}.{name}"
    wrapper = next((cls for cls in mro if _is_wrapper(cls)), None)
    return qualname if wrapper is None else f"{wrapper.__name__}.{name}"


def _told_apart(receiver: object) -> object:
    """What two bound methods' receivers are compared and hashed by.

    The object itself, as in Python, which asks neither its `__eq__` nor its
    `__hash__`. A builtin's value stands for itself: POOP makes `"abc"` anew
    each time a program reads the literal, where Python holds one.
    """
    kind = type(receiver)
    if kind.__module__ == "__main__" or kind.__hash__ is None:
        return id(receiver)
    return receiver


class _MethodBlock[**P, R](Block[P, R], name="block"):
    """A method read off an object, wrapped so it answers messages.

    `Object.__getattribute__` hands one of these back for `"abc".upper`, so a
    method read by writing it reads back as the same kind of object one
    fetched by name does — `_as_block`'s rule, applied to the spelling
    programs write and not only to `get_attr`.

    It answers everything a `Block` answers and calls like a *method*: the
    arity refusal stays CPython's (`str.upper() takes 1 positional argument
    but 2 were given`), and `Block`'s rewording would replace the message's
    own name with the word `block`. That is the whole reason; `_params` reads
    a signature without evaluating its annotations, so the rewording would be
    safe here too, and is declined on wording alone.

    What it does change is the *class* in that sentence, to the one CPython would name
    (`_cpython_name`): `[1].map(1, 2)` names `list.map()`, not `object.map()`, a class
    that does not answer `#map`, and `int.hash(1)` names `int.hash()`, not a bare
    `hash()`. Only a binding failure is renamed — one raised before the method's body
    runs, so no frame lies below this one — and a `TypeError` the body raises passes
    through untouched, whatever its text.
    """

    __slots__ = ("_read_off",)

    def __init__(self, fn: Callable[P, R], read_off: type | None = None) -> None:
        super().__init__(fn)
        # The class a `staticmethod` was read through; `_cpython_name` names it.
        self._read_off = read_off

    def __call__(self, /, *args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return self._fn(*args, **kwargs)
        except TypeError as exc:
            reraise_programs_own(exc)
            fn = cast("Renamable", self._fn)
            frozen = f"{fn.__qualname__}()"
            text = str(exc)
            traceback = exc.__traceback__
            if traceback is None or traceback.tb_next is not None:
                raise
            if not text.startswith(frozen):
                raise
            named = f"{_cpython_name(fn, self._read_off)}()"
            if named == frozen:
                raise
            raise mirrors.TypeError(named + text.removeprefix(frozen)) from None

    # Equality by the pair the bound method wraps — its receiver and its
    # underlying function — which is exactly what CPython's bound method
    # compares, and for the same reason: a program has to be able to ask "is
    # this the same callback?".
    #
    # `Object` compares by identity, and `__getattribute__` builds a fresh
    # wrapper on every read, so without this `s.upper == s.upper` would be
    # false, as would `.hash()` and every registry built on either. The shape
    # a reader hits is storing `obj.on_change` and later asking whether it is
    # already registered, where the answer would be no, every time, with
    # nothing to warn.
    #
    # `Block` itself keeps identity deliberately. It wraps a lambda, and two
    # lambdas with the same body are different blocks in Smalltalk as in
    # Python — so this lives here rather than on the base.
    def _identity(self) -> tuple[object, object]:
        # A bound method is its receiver and its function; a `staticmethod`'s
        # function, which the `message` descriptor also wraps here, is its own
        # identity — so two reads of `str.maketrans` are equal and
        # `str.maketrans == bytes.maketrans` is not.
        fn = self._fn
        return (_told_apart(getattr(fn, "__self__", None)), getattr(fn, "__func__", fn))

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, _MethodBlock):
            return unequal(other)
        return to_boolean(self._identity() == other._identity())

    def __hash__(self) -> int:
        # Consistent with __eq__ above, as CPython's bound method is: equal
        # methods must hash equally or `set`/`dict` membership contradicts `==`.
        return hash(self._identity())


class BoundBlock(Block[..., object], name="block"):
    """A callable object bound to its receiver, as Python's bound method is.

    What a `lru_cache_wrapper` or a `partial` in a class body answers when it
    is read off an object. It answers the messages of the callable too, so
    `obj.f.cache_clear()` reaches the cache.
    """

    __slots__ = ()

    def does_not_understand(self, name: Str) -> object:
        bound = cast("MethodType", self._fn)
        try:
            return getattr(bound.__func__, str(name))
        except AttributeError as exc:
            reraise_programs_own(exc)
            return super().does_not_understand(name)

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, BoundBlock):
            return unequal(other)
        return to_boolean(self._fn == other._fn)

    def __hash__(self) -> int:
        return hash(self._fn)
