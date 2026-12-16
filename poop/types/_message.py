"""CPython's operator wording, rewritten as message passing.

Every other leak in this family is reworded where the operation lives, because
a wrapper intercepts the call and owns the message. The operator path is the one
that cannot be: `"a" + 1` runs `Str.__add__`, which answers `NotImplemented`,
then `Int.__radd__`, which answers `NotImplemented` too, and only then does
CPython compose a sentence out of the two refusals. No wrapper ever sees the
failure, so there is nothing to catch and nothing to reword at the source.

    "a" + 1        ->  unsupported operand type(s) for +: 'str' and 'int'
    1 < "a"        ->  '<' not supported between instances of 'int' and 'str'
    [1, "a"].sorted()  ->  the same, from inside CPython's sort

`operand type(s)` describes an operator as a type-level protocol rather than a
message, which is the whole distinction POOP exists to make.

**This is the fragile half of the fix and is kept deliberately small.** Matching
another language's message text is a dependency on its internals: Python 3.14
already rewrote the unhashable-key error, and it can rewrite these. Two shapes
are recognised, nothing else, and anything unmatched passes through unchanged —
so a rewording upstream degrades to CPython's own text rather than to a crash.
`tests/test_message.py` pins both shapes against real CPython operations, so an
upgrade that changes them fails loudly instead of silently regressing.
"""

import builtins
import re
from typing import TYPE_CHECKING

# circular: all three import this module, directly or through the types
lazy from poop.executor import _ALLOWED_BUILTINS
lazy from poop.transformers import RESERVED_NAMES
lazy from poop.types import mirrors
lazy from poop.types.object import Object

# A tuple, not the string "aeiou": `"" in "aeiou"` is True, so a nameless type
# would answer `an ` — the empty string is a substring of every string.
_VOWELS = ("a", "e", "i", "o", "u")

# `unsupported operand type(s) for +: 'str' and 'int'` — arithmetic and the
# bitwise operators. The selector is whatever CPython names, `+=` included.
_ARITHMETIC = re.compile(
    r"^unsupported operand type\(s\) for (.+?): '(.+?)' and '(.+?)'$"
)

# `'<' not supported between instances of 'int' and 'str'` — the ordering
# comparisons, and what `sorted` / `min` / `max` surface from inside CPython.
_COMPARISON = re.compile(
    r"^'(.+?)' not supported between instances of '(.+?)' and '(.+?)'$"
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import NotImplementedType


# CPython names some operators by the builtin that also reaches them. POOP has
# no `pow()` or `divmod()` call — both are messages — so the selector is
# normalised back to the spelling a program can actually write.
_SELECTORS = {"** or pow()": "**", "divmod()": "divmod"}


def article(name: str) -> str:
    """`an int`, `a str` — the type name with the article that reads."""
    return f"an {name}" if name[:1].lower() in _VOWELS else f"a {name}"


# `unhashable type: 'list'` — CPython's bare sentence, which `Object.hash`
# rewords to match the richer one the two storage sites answer.
_UNHASHABLE = re.compile(r"^unhashable type: '(.+?)'$")

# `'str' object has no attribute 'x' and no __dict__ for setting new
# attributes` — what CPython says for `"abc".x = 5`, every wrapper declaring
# `__slots__`. It names a dunder `no_dunder_attribute` bans and advises about
# a `__dict__` the reader cannot inspect. Reworded here, where
# `exceptions.describe` and `Error.message()` both read, rather than in an
# `Object.__setattr__`, which would add a Python frame to every object
# construction in the language (every wrapper writes its payload in
# `__init__`).
_NO_STATE = re.compile(
    r"^'(.+?)' object has no attribute '.+?' and no __dict__ for setting new attributes$"
)


# `'int' object can't be awaited` — what CPython says for `x.await_()`, which
# `AwaitTransformer` rewrites to a bare `await`. Reworded here for the reason
# `_NO_STATE` is: checking at the await would cost a call on every await that
# succeeds. The remedy is `#await_`, since a message names no call.
_UNAWAITABLE = re.compile(r"^'(.+?)' object can't be awaited$")


# `Exceeds the limit (4300 digits) for integer string conversion; use
# sys.set_int_max_str_digits() to increase the limit` — what CPython says for
# an `int` written out in decimal past its limit, from `print`, `repr`,
# `str(...)` and a template alike; read from a text, the same sentence carries
# `: value has 5000 digits` after `conversion`. The remedy is a call no POOP
# program can make. Reworded here because no wrapper sees the failure: the
# digits are produced inside CPython, wherever a number is shown.
_DIGIT_LIMIT = re.compile(
    r"^Exceeds the limit \((\d+) digits\) for integer string conversion"
    r"(?:: value has (\d+) digits)?;"
)


def past_the_digit_limit(text: str) -> str | None:
    """POOP's wording for CPython's digit-limit sentence, or `None` if unmatched.

    The limit is read out of the sentence, since an environment can set it.
    `#hex` is the hint for the direction that has one: the power-of-two bases
    have no limit.
    """
    match = _DIGIT_LIMIT.prefixmatch(text)
    if match is None:
        return None
    limit, digits = match.groups()
    if digits is None:
        return (
            f"an int of more than {limit} digits cannot be written in decimal — "
            "send it #hex"
        )
    return f"int reads at most {limit} decimal digits, got {digits}"


# `property 'p' of 'A' object has no setter` — what CPython says for `a.p =
# 5` on a `@property` with no setter. Reworded here because the
# assignment fails inside CPython: `Object` defines no `__setattr__`, for the
# reason `_NO_STATE` gives.
_NO_SETTER = re.compile(r"^property '(.+?)' of '(.+?)' object has no setter$")


def is_computed(class_name: str, name: str) -> str:
    """The refusal for assigning to a property.

    One sentence for the plain assignment and for `set_attr`, as
    `holds_no_state` is for a value.
    """
    return (
        f"{class_name} computes #{name} — it cannot be assigned; "
        "change the state it is computed from"
    )


# `'int' object is not callable` — what CPython says for `(1)()`, and most
# often for `"a".print()()`, the answer of a message called by mistake.
# "Callable" is the word `no_callable` bans as a free function; POOP's word
# for a thing that is called is a block. Reworded here because the call fails
# inside CPython, before any POOP frame runs.
_NOT_CALLABLE = re.compile(r"^'(.+?)' object is not callable$")


def cannot_be_called(class_name: str) -> str:
    return f"{article(class_name)} cannot be called — it is not a block"


def cannot_be_awaited(class_name: str) -> str:
    return (
        f"{class_name} cannot be awaited — send #await_ to a coroutine, "
        "the value an async method answers"
    )


def holds_no_state(class_name: str) -> str:
    """The refusal for attaching state to a value.

    One sentence for `set_attr`, `del_attr` and the plain assignment: two
    copies of the replacement drift, and the native one names `__dict__`.
    """
    return (
        f"{class_name} is a value — it holds no state of its own; "
        "only an object of a class you defined can be given one"
    )


def cannot_be_hashed(exc: TypeError) -> str | None:
    """POOP's wording for `unhashable type: 'list'`, or `None` if unmatched.

    `no_hash` bans `hash(x)` and names `obj.hash()`, so the substitute answers
    as the two places that reach the *same* condition do, saying where the
    value was going:

        {[1]}                # cannot use 'list' as a set element (…)
        {}.at_put([1], 2)    # cannot use 'list' as a dict key (…)
        [1, 2].hash()        # list cannot be hashed — … (unhashable type: …)

    CPython's bare form says "type" where POOP says class, quotes the class the
    CPython way, and — the part a reader needs — says neither why nor what to do
    instead. It also carries no call, no dunder and no operator, which is why
    the wording sweep cannot see it.

    CPython's own text is kept in parentheses for the reason `_cloak`'s
    docstring gives for the storage sites keeping it: Python 3.14 put both
    spellings in one line, and dropping the second loses the word a reader
    searching for this failure will actually have.
    """
    match = _UNHASHABLE.prefixmatch(str(exc))
    if match is None:
        return None
    kind = match.group(1)
    return (
        f"{kind} cannot be hashed — a mutable object has no place "
        f"as a set element or a dict key (unhashable type: {kind!r})"
    )


def too_deep() -> str:
    """POOP's wording for a recursion that ran out of room.

    ADR 34 says why this one matters more here than in Python
    (`doc/adr/0034-only-the-exceptions-poop-can-reach-are-mirrored.md`):
    `RecursionError` is mirrored because recursion is POOP's substitute for
    every loop, which makes it the most reachable failure. CPython's
    sentence names no receiver, offers no substitute, and — the part that
    actually misleads — states a limit measured in Python frames, six of which
    go to one POOP message send.

    The substitutes are named by shape, which is what a reader who hit this
    needs and what `maximum recursion depth exceeded` cannot tell them: a loop
    written as recursion has `while_true`, and a walk over a collection has the
    iteration protocol. Neither is discoverable from CPython's text.

    Takes no exception: unlike every other rewrite here, this one does not read
    CPython's text at all. Both spellings mean the same thing to a POOP program
    — `maximum recursion depth exceeded` from the frame counter, and `Stack
    overflow (used 8148 kB) while calling a Python object` from the C-stack
    guard — so matching either would only add a way to miss one.
    """
    return (
        "this recursion went too deep — a loop is spelt "
        "(lambda: cond).while_true(lambda: …) and a walk over a collection "
        "col.do(lambda item: …); recursion is for structures that nest"
    )


def no_format_spec(kind: str) -> str:
    """The refusal for a receiver that takes no format spec at all.

    Shared by POOP's two formatting spellings, which is the point: `Object.
    format` and the template path answer the same sentence, where CPython's
    `unsupported format string passed to list.__format__` names a dunder
    `no_dunder_attribute` will not let a program spell, from a construct the
    reader wrote with braces.
    """
    return f"{kind} takes no format spec — only a number, a string or bytes does"


def describe_operand(obj: object) -> str:
    """`an int` for a value, `the class int` for a class.

    An operand that is a class names itself, as a receiver does through
    `receiver_label`: `type(int)` is the metaclass, and `_AliasMeta` is a
    word no program can write.
    """
    if isinstance(obj, type):
        return f"the class {obj.__name__}"
    return article(type(obj).__name__)


def binary_refusal(receiver: str, selector: str, operand: str) -> str:
    """POOP's answer when a receiver will not take that operand for `selector`.

    Deliberately the same shape as `MessageNotUnderstood`'s (`int does not
    understand #plus`), since it is the same kind of refusal: the receiver was
    sent something it does not answer. The operator is kept as the reader typed
    it rather than translated to a verb — POOP allows binary operators, so `+`
    is the spelling in the program.
    """
    return f"{receiver} does not understand #{selector} with {article(operand)}"


def answered[T](
    result: T | NotImplementedType, receiver: str, selector: str, other: object
) -> T:
    """`result`, or the operator's refusal when it is `NotImplemented`.

    A message that mirrors an operator (`pow`, `divmod`) calls the dunder and
    completes the protocol CPython would: when both sides decline, CPython
    composes `unsupported operand type(s)` and `poop_message` rewords it into
    `binary_refusal`'s sentence. The message has no CPython to fall back on,
    so it raises the same sentence itself.
    """
    if result is NotImplemented:
        raise mirrors.TypeError(
            binary_refusal(receiver, selector, type(other).__name__)
        )
    return result


def withheld_builtin(name: str) -> str | None:
    """POOP's sentence for a Python builtin the allow-list keeps out, or None.

    Left alone, `copyright`, `NotImplemented`, `OSError` and the rest would
    answer `name 'copyright' is not defined` — the sentence a misspelt
    variable gets, with nothing to say that POOP *chose* not to offer the
    name. Derived from `builtins` minus the allow-list rather than tabulated,
    so it cannot fall behind as a hand-kept list does.

    Only the names a program can reach this way are reworded. A name a
    validator bans never gets here — `len` is refused at parse time — so the
    sentence does not point at `:explain`, which would have nothing to say.
    """
    if name not in vars(builtins):
        return None
    value = vars(builtins)[name]
    # Allowed, or rewritten to a wrapper or a mirror (both reserved): a program
    # reaches each of these, so none is withheld — and `:explain frozendict`
    # must not say so.
    if name in _ALLOWED_BUILTINS or name in RESERVED_NAMES:
        return None
    if isinstance(value, type) and issubclass(value, BaseException):
        return f"{name!r} is a Python exception POOP does not mirror"
    return f"{name!r} is a Python builtin POOP does not offer"


def _native_label(obj: object) -> str:
    """How CPython's object names itself: `typing.TypeVar`, `typing.Optional`."""
    kind = obj if isinstance(obj, type) else type(obj)
    # A private class, `typing._SpecialForm`, is no name a program wrote:
    # the object's own repr is, `typing.Optional`.
    if kind.__name__.startswith("_"):
        return repr(obj)
    if kind.__module__ == "builtins":
        return kind.__qualname__
    return f"{kind.__module__}.{kind.__qualname__}"


def _not_understood_by_a_native(exc: AttributeError) -> str | None:
    """POOP's refusal for a message sent to one of Python's own objects.

    `typing`'s objects, a `TypeVar` or an alias, answer no POOP message
    (ADR 274), and CPython words the miss as `'typing.TypeVar' object has
    no attribute 'print'`, or as the bare name for a special form
    (`doc/adr/0284-a-python-object-refuses-a-message-in-poop-s-words.md`).
    """
    # Read past the mirror's own lookup, which refuses `obj` and `name` to a
    # program as Python's attributes.
    obj = object.__getattribute__(exc, "obj")
    name = object.__getattribute__(exc, "name")
    if obj is None or name is None or isinstance(obj, Object):
        return None
    if isinstance(obj, type) and issubclass(obj, Object):
        return None
    label = _native_label(obj)
    owner = label.partition(".")[0] if "." in label else "Python"
    return (
        f"{label} does not understand #{name} — it is {owner}'s own object "
        "and answers no POOP message"
    )


def _reworded_attribute_error(text: str) -> str | None:
    stateless = _NO_STATE.prefixmatch(text)
    if stateless is not None:
        return holds_no_state(stateless.group(1))
    computed = _NO_SETTER.prefixmatch(text)
    if computed is not None:
        name, class_name = computed.groups()
        return is_computed(class_name, name)
    return None


def _reworded_type_error(text: str) -> str | None:
    unawaitable = _UNAWAITABLE.prefixmatch(text)
    if unawaitable is not None:
        return cannot_be_awaited(unawaitable.group(1))
    uncallable = _NOT_CALLABLE.prefixmatch(text)
    if uncallable is not None:
        return cannot_be_called(uncallable.group(1))
    return None


# The sentences read by the class that raises them: a pattern is tried only
# against an exception of its own kind, so a program's `ValueError` whose text
# happens to match a `TypeError`'s pattern is left alone.
_REWORDINGS: tuple[tuple[type[BaseException], Callable[[str], str | None]], ...] = (
    (AttributeError, _reworded_attribute_error),
    (TypeError, _reworded_type_error),
    (ValueError, past_the_digit_limit),
)


def poop_message(exc: BaseException) -> str:
    """`str(exc)`, with the CPython sentences that name a construct POOP
    forbids, or offer no remedy, reworded."""
    if isinstance(exc, NameError) and exc.name is not None:
        withheld = withheld_builtin(exc.name)
        if withheld is not None:
            return withheld
    if isinstance(exc, AttributeError):
        foreign = _not_understood_by_a_native(exc)
        if foreign is not None:
            return foreign
    text = str(exc)
    for kind, reword in _REWORDINGS:
        if isinstance(exc, kind):
            reworded = reword(text)
            if reworded is not None:
                return reworded
    # Both patterns capture (selector, left, right) in that order, which is
    # why one unpacking serves them.
    match = _ARITHMETIC.prefixmatch(text) or _COMPARISON.prefixmatch(text)
    if match is None:
        return text
    selector, receiver, operand = match.groups()
    return binary_refusal(receiver, _SELECTORS.get(selector, selector), operand)
