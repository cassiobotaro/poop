"""Smalltalk selectors mapped to the POOP messages that answer them.

`difflib` measures *string* similarity, but Smalltalk → POOP is a *vocabulary*
mapping, so it only ever reaches the selectors whose spelling POOP happened to
keep. Measured against ten real selectors it scored three — `printNl`, `do:`
and `ifTrue:`, all three cases where both languages chose the same word — and
answered confidently wrong on the rest: `size` suggests `slice`, `inject:into:`
suggests `insert`, `notNil` suggests `not_`. No similarity cutoff fixes that;
there is no letter shared between `size` and `len`. The mapping has to be
written down.

Only selectors POOP spells differently are listed. `includes:`, `do:` and
`reversed` already answer under their own names, so they never reach here.
"""

import difflib
import inspect
from types import MemberDescriptorType

from poop.types._message import article

# Smalltalk drops its colons at POOP's call sites (`xs.collect(...)`), so the
# keys are what actually lands in `__getattr__`. A row is either the POOP
# *message* that answers the selector, shown as `#name` and only when the
# receiver has it, or a `(spelling, needs)` pair for a selector whose twin is
# not one message — `first` is `.at(0)`, `timesRepeat:` is a `range` loop —
# shown as written, when the receiver answers `needs` (or always, for
# `None`). The common collection selectors (`first`, `isEmpty`,
# `detect:ifNone:`) have rows too: a selector left out falls through to
# difflib, which can answer one with something like `did you mean #assert_?`.
# A block's own selectors (`value`, `on:do:`, `ensure:`) need `while_true`:
# their spelling calls or wraps the receiver, which is right for a block and
# for nothing else, and `while_true` is what only a block answers.
type SelectorRow = str | tuple[str, str | None]

SMALLTALK_SELECTORS: dict[str, SelectorRow] = {
    "add": "append",
    "addAll": "extend",
    "addFirst": (".insert(0, item)", "insert"),
    "addLast": "append",
    "allButFirst": (".slice(1)", "slice"),
    "allButLast": (".slice(0, -1)", "slice"),
    "allSatisfy": "all",
    "anySatisfy": "any",
    "asArray": ("list(...)", None),
    "asCharacter": "chr",
    "asDictionary": ("dict(...)", None),
    "asFloat": ("float(...)", None),
    "asInteger": ("int(...)", None),
    "asLowercase": "lower",
    "asOrderedCollection": ("list(...)", None),
    "asSet": ("set(...)", None),
    "asSortedCollection": "sorted",
    "asString": ("str(...)", None),
    "asUppercase": "upper",
    "asciiValue": "ord",
    "associations": "items",
    "atIfAbsent": "get",
    "atIfAbsentPut": "setdefault",
    "beginsWith": "startswith",
    "betweenAnd": ("a <= x <= b", None),
    "ceiling": "ceil",
    "collect": "map",
    "copyFrom": "slice",
    "copyFromTo": "slice",
    "copyReplaceAllWith": "replace",
    "detect": "find",
    "detectIfNone": (".find(lambda item: …, default=…)", "find"),
    "detectMax": (".max(key=lambda item: …)", "max"),
    "detectMin": (".min(key=lambda item: …)", "min"),
    "displayNl": "print",
    "displayString": ("str(...)", None),
    "doWithIndex": (".enumerate().do(lambda index, item: …)", "enumerate"),
    "endsWith": "endswith",
    "ensure": ("Try(block).finally_(lambda: …)", "while_true"),
    "first": (".at(0)", "at"),
    "ifFalse": "if_false",
    "ifFalseIfTrue": "if_false_if_true",
    "ifNil": "if_none",
    "ifNilIfNotNil": "if_none_if_not_none",
    "ifNotNil": "if_not_none",
    "ifNotNilIfNil": "if_not_none_if_none",
    "ifTrue": "if_true",
    "ifTrueIfFalse": "if_true_if_false",
    "includesKey": "includes",
    "includesSubstring": "includes",
    "indexOf": "index",
    "inject": "reduce",
    "injectInto": "reduce",
    "isDigit": "isdigit",
    "isEmpty": "len",
    "isKindOf": "is_instance",
    "isLetter": "isalpha",
    "isLowercase": "islower",
    "isNil": "is_none",
    "isUppercase": "isupper",
    "keysAndValuesDo": (".items().do(lambda key, value: …)", "items"),
    "keysDo": (".keys().do(lambda item: …)", "keys"),
    "last": (".at(-1)", "at"),
    "lines": "splitlines",
    "messageText": "message",
    "new": ("Foo(…)", None),
    "notEmpty": "len",
    "notNil": "not_none",
    "occurrencesOf": "count",
    "onDo": ("Try(block).except_(ExcType, lambda e: …).run()", "while_true"),
    "perform": "get_attr",
    "printNl": "print",
    "printString": "repr",
    "reject": "filter_false",
    "removeFirst": (".pop(0)", "pop"),
    "removeKey": "pop",
    "removeLast": "pop",
    "respondsTo": "has_attr",
    "reverse": "reversed",
    "reverseDo": (".reversed().do(lambda item: …)", "reversed"),
    "rounded": "round",
    "second": (".at(1)", "at"),
    "select": "filter",
    "signal": "raise_",
    "size": "len",
    "startsWith": "startswith",
    "subclass": ("class Foo(Parent): …", None),
    "substrings": "split",
    "timesRepeat": ("range(n).do(lambda item: …)", None),
    "to": ("range(a, b)", None),
    "toByDo": ("range(a, b, step).do(lambda item: …)", None),
    "toDo": ("range(a, b).do(lambda item: …)", None),
    "trimSeparators": "strip",
    "truncated": "trunc",
    "value": ("block(…)", "while_true"),
    "valueValue": ("block(…)", "while_true"),
    "valuesDo": (".values().do(lambda item: …)", "values"),
    "withCollect": (".zip(other).map(lambda a, b: …)", "zip"),
    "withDo": (".zip(other).do(lambda a, b: …)", "zip"),
    "withIndexDo": (".enumerate().do(lambda index, item: …)", "enumerate"),
}


def _smalltalk_hint(obj: object, name: str) -> str | None:
    """The Smalltalk row for `name`, if the receiver can honour it."""
    row = SMALLTALK_SELECTORS.get(name)
    if row is None:
        return None
    if isinstance(row, str):
        spelling, needs = f"#{row}", row
    else:
        spelling, needs = row
    if needs is not None and not hasattr(obj, needs):
        return None
    return f"Smalltalk's #{name} is {spelling} here"


# Names programmers bring from JavaScript, Java, Ruby and C#, keyed by the
# receiver's builtin name — the table Python 3.15 added to `AttributeError`
# (`traceback._CROSS_LANGUAGE_HINTS`), which is private to CPython and so
# copied rather than imported. Each row keeps CPython's hint where POOP has the
# same message, and translates it where CPython's names a construct POOP
# forbids: `contains` → `Use 'x in list'` is `no_in`'s ban, `put` → `Use d[k]
# = v` is `no_subscript`'s. The float rows (`__or__` and its siblings) are
# left out — a dunder never reaches the hook. The receiver is matched through
# its MRO, as CPython's `isinstance` does, so a program's `class Stack(list)`
# gets the list rows.
CROSS_LANGUAGE_HINTS: dict[tuple[str, str], str] = {
    # list — JavaScript/Ruby, then Java/C#
    ("list", "push"): "did you mean #append?",
    ("list", "concat"): "did you mean #extend?",
    ("list", "addAll"): "did you mean #extend?",
    ("list", "contains"): "did you mean #includes?",
    # CPython's `("list", "add")` row — `use a set?` — is the Smalltalk table's
    # `add` → `append` here, consulted first.
    # str — JavaScript
    ("str", "toUpperCase"): "did you mean #upper?",
    ("str", "toLowerCase"): "did you mean #lower?",
    ("str", "trimStart"): "did you mean #lstrip?",
    ("str", "trimEnd"): "did you mean #rstrip?",
    # dict — Java/JavaScript
    ("dict", "keySet"): "did you mean #keys?",
    ("dict", "entrySet"): "did you mean #items?",
    ("dict", "entries"): "did you mean #items?",
    ("dict", "putAll"): "did you mean #update?",
    ("dict", "put"): "did you mean #at_put?",
    # tuple — a mutable message on an immutable receiver
    ("tuple", "append"): "did you mean to use a list?",
    ("tuple", "extend"): "did you mean to use a list?",
    ("tuple", "insert"): "did you mean to use a list?",
    ("tuple", "remove"): "did you mean to use a list?",
    # frozenset — the same, one type over
    ("frozenset", "add"): "did you mean to use a set?",
    ("frozenset", "remove"): "did you mean to use a set?",
    ("frozenset", "discard"): "did you mean to use a set?",
    ("frozenset", "update"): "did you mean to use a set?",
    # frozendict — CPython's one row, plus `at_put`, the message `no_subscript`
    # names for `d[k] = v` and so the one a POOP program sends first.
    ("frozendict", "update"): "did you mean to use a dict?",
    ("frozendict", "at_put"): "did you mean to use a dict?",
    # bool — `~True` is deprecated in 3.15 and removed in 3.16; this is the
    # warning's advice ("use the 'not' operator for boolean negation or
    # ~int(x) if you really want the bitwise inversion of the underlying
    # int") in POOP's vocabulary.
    ("bool", "bit_invert"): (
        "did you mean #not_? the bitwise inversion is the int's — "
        "send #bit_invert to int(flag)"
    ),
    # The lazy views: `map`, `filter`, `zip` and `enumerate` answer the
    # consuming messages (`do`, `sum`, `find`, `sorted`, …) and not the
    # sequence ones, and without a row `xs.map(f).len()` would answer `try
    # :methods` — true and useless. One sentence names what to do.
    **{
        (
            view,
            selector,
        ): f"{article(view)} is lazy; materialize it with list(...) first"
        for view in ("map", "filter", "zip", "enumerate")
        for selector in ("len", "at", "reversed", "includes", "count", "index")
    },
}


def is_message(name: str) -> bool:
    """A name user code may send — the predicate `Object.dir()` uses.

    Every `_`-prefixed name is hidden: dunders (`no_dunder_attribute` bans
    them), the mangled `_poop_*` bindings, and the single-underscore internals
    `_reject_private` refuses at runtime. Four surfaces answer the same
    question — `dir()`, `:methods`, the near-miss hint below, and the REPL's
    tab-completion — and all four ask this one. A copy spelt `not
    name.startswith("__")` would offer `x._value`, the raw Python value behind
    the wrapper, as a completion: the encapsulation leak taught by the tool
    meant to teach the language.
    """
    return not name.startswith("_")


def is_dunder(name: str) -> bool:
    """`__name__`-shaped — Python's protocol, never POOP's message surface.

    The one copy of the test the dunder ban, the private ban and the two
    `__getattr__` hooks all ask.
    """
    return name.startswith("__") and name.endswith("__")


def receiver_label(obj: object) -> str:
    """How a receiver names itself in a message about it.

    A class answers its own name — `type(cls)` says `PoopMeta`, an internal no
    program can write. Shared with `:methods`, whose header would otherwise
    read `PoopExcMeta understands … messages` for `ValueError`.
    """
    return obj.__name__ if isinstance(obj, type) else type(obj).__name__


def not_understood(label: str, name: str, hint: str) -> str:
    """`<label> does not understand #<name> — <hint>`, the refusal's one shape."""
    return f"{label} does not understand #{name} — {hint}"


def explain(obj: object, name: str, label: str | None = None) -> str:
    """The `does not understand` message, with the best hint available.

    Three shapes, most specific first: the Smalltalk selector this receiver
    spells differently, a close match for a typo, or a pointer at `:methods`.

    `label` overrides how the receiver names itself. Only `Error` passes it:
    the wrapper is cloaked as `object` because no exception name is true for
    the *class*, while an instance stands for exactly one and already answers
    its name through `class_()`, `class_name()` and `__str__`. Deriving it
    here instead would mean asking every receiver for its class, which is a
    message a proxy is free to answer with anything.
    """
    if label is None:
        label = receiver_label(obj)
    smalltalk = _smalltalk_hint(obj, name)
    if smalltalk is not None:
        return not_understood(label, name, smalltalk)
    foreign = _cross_language_hint(obj, name)
    if foreign is not None:
        return not_understood(label, name, foreign)
    moved = _moved_to_math_hint(obj, name)
    if moved is not None:
        return not_understood(label, name, moved)
    # Only Python's own machinery asks for a private name: `enum` probes every
    # member for `_value_` as `poop` is imported, and a program cannot spell
    # one. There is no typo to guess, and guessing scans every message.
    # `name` itself is there when it is an attribute not set yet, as an `SMTP`'s
    # `user` is before `login`.
    known = (
        [n for n in dir(obj) if is_message(n) and n != name] if is_message(name) else []
    )
    # 0.7, not difflib's default 0.6. With the tables above carrying the
    # Smalltalk and the foreign vocabularies, all that is left here is typos,
    # and those score high: measured over six real ones and four nonsense
    # names, 0.6 caught 6/6 but invented `frobnicate` → `from_bytes` and
    # `blerg` → `clear`, while 0.7 caught 5/6 and invented nothing. Losing
    # `lenght` → `len` is cheaper than confidently naming a message the user
    # never meant.
    matches = difflib.get_close_matches(name, known, n=1, cutoff=0.7)
    if matches:
        return not_understood(label, name, f"did you mean #{matches[0]}?")
    nested = _nested_hint(obj, name, known)
    if nested is not None:
        return not_understood(label, name, f"did you mean #{nested}?")
    return not_understood(label, name, "try :methods to list its messages")


# The `math` functions ADR 67 made messages of a number and ADR 94 moved to
# `Math`, keyed by the builtin that answered them: a number answers only what
# Python's own `int` or `float` answers, and none of these is one of theirs.
# `bool` keeps the int side's six, as it delegated them.
_INTEGER_SIX = frozenset({"isqrt", "factorial", "gcd", "lcm", "comb", "perm"})
_MOVED_TO_MATH: dict[str, frozenset[str]] = {
    "int": _INTEGER_SIX,
    "bool": _INTEGER_SIX,
    "float": frozenset(
        {"isnan", "isinf", "isfinite", "isnormal", "issubnormal", "signbit"}
    ),
}

# The four that take more than the number, so the spelling shows the rest.
_MORE_ARGUMENTS = frozenset({"gcd", "lcm", "comb", "perm"})


def _moved_to_math_hint(obj: object, name: str) -> str | None:
    """Where a `math` function a number once answered lives now, if `name` is one.

    The receiver is written as the first argument, so the hint is the line to
    write: `(5).factorial()` is told `Math.factorial(5)`. A class receiver has
    no value to show, and is written as the parameter `math` names.
    """
    mro = obj.__mro__ if isinstance(obj, type) else type(obj).__mro__
    for cls in mro:
        if name in _MOVED_TO_MATH.get(cls.__name__, frozenset()):
            break
    else:
        return None
    if isinstance(obj, type):
        first = "x" if cls.__name__ == "float" else "n"
    else:
        first = str(obj)
    more = ", …" if name in _MORE_ARGUMENTS else ""
    return f"it is a Math function: Math.{name}({first}{more})"


def _cross_language_hint(obj: object, name: str) -> str | None:
    """The row of `CROSS_LANGUAGE_HINTS` for this receiver, if any."""
    mro = obj.__mro__ if isinstance(obj, type) else type(obj).__mro__
    for cls in mro:
        hint = CROSS_LANGUAGE_HINTS.get((cls.__name__, name))
        if hint is not None:
            return hint
    return None


def _nested_hint(obj: object, name: str, attrs: list[str]) -> str | None:
    """`inner.name` when one of the receiver's attributes answers `name`.

    Python 3.15's nested-attribute hint (`Did you mean '.inner.area' instead
    of '.area'?`), one level deep and over at most twenty attributes, as
    CPython bounds it. Nothing runs: an attribute that is a descriptor on the
    class — a method, a property — is skipped, and the inner object is asked
    statically, so no `__getattr__` and no `does_not_understand` fires while
    composing a hint about another one. The REPL's completer uses the same
    `getattr_static` for the same reason.
    """
    for attr in attrs[:20]:
        on_class = inspect.getattr_static(type(obj), attr, None)
        # A `__slots__` member is a descriptor too, but reading it runs
        # nothing — and every POOP class declares its state that way, so
        # skipping it would skip every receiver the hint exists for.
        if hasattr(on_class, "__get__") and not isinstance(
            on_class, MemberDescriptorType
        ):
            continue
        # Safe to read now: a plain attribute or a slot runs no code. The
        # inner object is still asked statically, so its own hook stays quiet.
        inner = getattr(obj, attr, None)
        if inner is not None and inspect.getattr_static(inner, name, None) is not None:
            return f"{attr}.{name}"
    return None
