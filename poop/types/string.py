import builtins
import re
from _string import formatter_field_name_split  # ty: ignore[import-not-found] — CPython's own, which `string.Formatter` uses
from string import Formatter as _Formatter
from typing import TYPE_CHECKING, ClassVar, Never, cast

from poop.types import mirrors
from poop.types._affix import affix_needle
from poop.types._argument import (
    a_bound,
    a_collection,
    a_fill,
    a_mapping,
    a_needle,
    an_int,
    max_split,
    text_like,
    translation_table,
)
from poop.types._at import at_index, no_element_equal_to
from poop.types._codec import encoded
from poop.types._iterable_mixin import _IterableMixin
from poop.types._message import article, no_format_spec
from poop.types._ordered import _OrderedMixin
from poop.types._printf import printf
from poop.types._raised import reraise_programs_own
from poop.types._reflected import repeated
from poop.types._repeat import _repeat_count
from poop.types._sentinel import MISSING, NOT_A_COUNT
from poop.types._unwrap import _is_absent, _unwrap, _unwrap_bool
from poop.types._value_eq import _ValueEqMixin
from poop.types.boolean import to_boolean
from poop.types.exceptions import PoopExcMeta
from poop.types.int import Int
from poop.types.list import List
from poop.types.object import Object
from poop.types.slice import _resolve_py_slice
from poop.types.str_iterator import StrIterator
from poop.types.tuple import Tuple

# circular: _bridge imports string
lazy from poop.types._bridge import to_poop
lazy from poop.types._lookup import a_lookup
lazy from poop.types._template_field import as_field

# circular: bytes imports string
lazy from poop.types.bytes import Bytes

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Iterator

    from poop.types._index import Index
    from poop.types.boolean import Boolean
    from poop.types.dict import Dict
    from poop.types.frozen_dict import FrozenDict
    from poop.types.mapping_proxy import MappingProxy
    from poop.types.none import NoneClass
    from poop.types.slice import Slice

    type PoopMapping = Dict | FrozenDict | MappingProxy


# `Unknown format code 'd' for object of type 'str'`.
_UNKNOWN_CODE = re.compile(r"^Unknown format code '(.+?)' for object of type '(.+?)'$")
# The sibling shape: a spec CPython cannot parse at all, rather than one it
# parsed and the receiver would not take.
_BAD_SPEC = re.compile(r"^Invalid format specifier '(.*?)' for object of type '(.+?)'$")
# The `TypeError` half, which names a dunder `no_dunder_attribute` will not let
# a program spell. `Object.format` and the template path both word it through
# `no_format_spec`.
_NO_SPEC = re.compile(r"^unsupported format string passed to (.+?)\.__format__$")


def _reject_field_access(template: str) -> None:
    """Refuse a format field that reaches a name starting with `_`.

    `str.format` reads attributes at *runtime*, from inside a string literal
    no validator can read, so without this `"{0.__class__}".format(5)` would
    print `<class 'int'>`, reopening what `no_dunder_attribute` closes, and
    `{0._cache}` what `no_private_attribute` closes. Any other field reads as
    in Python, `{0.name}` and `{0[key]}` both
    (`doc/adr/0262-printf-style-formatting-and-format-fields-run-as-in-python.md`).

    Only the field *name* is inspected — a format spec may legitimately carry a
    dot (`{:.2f}`), and `Formatter.parse` already splits the two. The recursion
    covers a nested spec, which is parsed again at format time and would
    otherwise smuggle the same access through (`"{0:{1.__class__}}"`).
    """
    for _, field, spec, _ in _Formatter().parse(template):
        if field:
            reject_private_field(field)
        if spec:
            _reject_field_access(spec)


def reject_private_field(field: str) -> None:
    """Refuse `field` when one of its attribute names starts with `_`.

    Shared with `String.Formatter.get_field`. An item key is data, so
    `{0[_id]}` reads the entry `"_id"`, as in Python.
    """
    _, rest = formatter_field_name_split(field)
    for is_attribute, key in rest:
        if is_attribute and str(key).startswith("_"):
            raise _field_access_refusal(field, str(key))


def _field_access_refusal(field: str, name: str) -> Exception:
    """The refusal of `{field}`, which reaches the attribute `name`."""
    return mirrors.ValueError(
        f"{{{field}}} is forbidden — {name} starts with _, "
        "and a format field reaches no name a program cannot send"
    )


def _offered(named: Collection[object]) -> str:
    """`: a, b` — the names a template could have used, or nothing.

    The keys alone, so a `format_map` mapping passes as a `format` keyword
    dict does. `str`, not `repr`, so a name reads as the template spells it;
    the sort is over the spellings because such a mapping may carry keys that
    are not strings.
    """
    return f": {', '.join(sorted(str(k) for k in named))}" if named else " it"


def _template_refusal(exc: ValueError | TypeError) -> Exception:
    """POOP's wording for the failures a format spec raises.

    `Unknown format code 'd' for object of type 'str'` names a "format code"
    and an "object of type" — the type-level protocol `_message.py` rewrites
    everywhere else. The brace errors are the template parser's own and say
    `format string`, which is Python's name for what POOP calls a template.

    Shared by both spellings POOP offers: `Str.format`, the template surface,
    and `Object.format`, the substitute `no_format` *names*. So
    `"{0:d}".format(2.5)` and `(2.5).format("d")` both answer `a float cannot
    be formatted with 'd'`: same value, same code, same failure, and the
    spelling a validator sends the reader to answers in POOP's terms too.

    `Invalid format specifier` needs its own pattern, because the fallback
    below only rewrites `format string` and that sentence contains neither
    brace wording nor a format code. The `TypeError` sentence lives in
    `no_format_spec`, and both call sites compose it from there.
    """
    # POOP's own refusal — `_reject_field_access`'s — passes through
    # untouched, on the test `reword_if_native` uses for the same reason.
    if isinstance(type(exc), PoopExcMeta):
        return exc
    text = str(exc)
    match = _UNKNOWN_CODE.prefixmatch(text)
    if match is not None:
        code, kind = match.groups()
        return mirrors.ValueError(f"{article(kind)} cannot be formatted with {code!r}")
    match = _BAD_SPEC.prefixmatch(text)
    if match is not None:
        spec, kind = match.groups()
        return mirrors.ValueError(
            f"{spec!r} is not a format spec {article(kind)} understands"
        )
    match = _NO_SPEC.prefixmatch(text)
    if match is not None:
        return mirrors.TypeError(no_format_spec(match.group(1)))
    if isinstance(exc, TypeError):
        # Any other `TypeError` came out of a class's own format, not out of
        # the template: the rewording below is for the parser's sentences.
        return exc
    return mirrors.ValueError(text.replace("format string", "template"))


def _opt_text(chars: object, selector: str) -> str | None:
    """The optional `chars` of the strip family, or POOP's refusal.

    CPython names the message as a bare word and its own default in one breath
    — `strip arg must be None or str` — where `None` is a value POOP spells
    `none` and "arg" is not a word the language uses.
    """
    if _is_absent(chars):
        return None
    return text_like(chars, selector, "a str", (str,))


class Str(_OrderedMixin, _ValueEqMixin, _IterableMixin["Str"], Object, name="str"):
    """A string, and a collection like any other.

    `no_map`, `no_filter`, `no_all`, `no_any` and `no_loops` each name a
    message on the collection as the substitute, and `_IterableMixin` supplies
    them, so a `Str`, the most-written receiver in the language, inherits it
    and answers `#do` without iteration driven by hand through the cursor. The
    three string-specific messages
    (`find`, `count`, `index`, which search for a substring rather than for a
    match) override the mixin's below, and `sum` refuses.
    """

    __slots__ = ("_value",)
    _eq_attr: ClassVar[str] = "_value"
    _eq_group: ClassVar[str | None] = "str"
    _order_group: ClassVar[str | None] = "str"

    def __init__(self, value: str | Str) -> None:
        self._value = value._value if isinstance(value, Str) else value

    def len(self) -> Int:
        return Int(len(self._value))

    def __len__(self) -> int:
        return len(self._value)

    def ord(self) -> Int:
        try:
            return Int(ord(self._value))
        except TypeError as exc:
            # CPython answers `ord() expected a character, but string of
            # length 3 found` — the builtin spelled as the call this message
            # substitutes.
            reraise_programs_own(exc)
            raise mirrors.TypeError(
                f"#ord expects a single character, got {len(self._value)}"
            ) from None

    def input(self) -> Str:
        try:
            return Str(builtins.input(self._value))
        except EOFError as exc:
            # `EOF when reading a line` names CPython's own end-of-file
            # condition and the *line* the reader never asked for. A pipe
            # rather than a terminal is enough to reach it, as
            # `examples/basics/greet.py` does when its stdin is closed.
            reraise_programs_own(exc)
            raise mirrors.EOFError("there is no more input to read") from None

    def at(self, index: Index) -> Str:
        return Str(at_index(self._value, index, self))

    def slice(
        self,
        start_or_slice: Index | Slice | NoneClass | None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> Str:
        py = _resolve_py_slice(start_or_slice, stop, step)
        return Str(self._value[py])

    def __iter__(self) -> Iterator[Str]:
        return map(Str, self._value)

    def iter(self) -> StrIterator:
        return StrIterator(self)

    def sum(self, start: Object | MISSING = MISSING) -> Never:  # noqa: ARG002 — refuses either way
        # The one mixin message a string must not answer: `sum("ab")` is a
        # TypeError in CPython, and adding the characters up would answer the
        # string back, which is `join`'s job.
        raise mirrors.TypeError(
            "str cannot be summed — send #join to a list of pieces instead"
        )

    def includes(self, char: Str) -> Boolean:
        # `includes` is the substitute `no_in` points at, so its refusal must
        # not quote the banned operator in its Python spelling, as CPython's
        # `'in <string>' requires string as left operand, not int` does.
        return to_boolean(text_like(char, "includes", "a str", (str,)) in self._value)

    def __contains__(self, item: object) -> bool:
        if isinstance(item, Str):
            return item._value in self._value
        return False

    def reversed(self) -> Str:
        # A `Str`, as `slice` and `at` on this receiver already answer one:
        # every other collection answers its own kind from `reversed`, so a
        # `List` of one-character `Str`s would make this the single message on
        # a string that changes the type, and would break `s.reversed().upper()`.
        # The list spelling stays reachable as `list(s.reversed())`.
        return Str(self._value[::-1])

    def upper(self) -> Str:
        return Str(self._value.upper())

    def lower(self) -> Str:
        return Str(self._value.lower())

    def capitalize(self) -> Str:
        return Str(self._value.capitalize())

    def title(self) -> Str:
        return Str(self._value.title())

    def swapcase(self) -> Str:
        return Str(self._value.swapcase())

    def strip(self, chars: Str | NoneClass | None = None) -> Str:
        return Str(self._value.strip(_opt_text(chars, "strip")))

    def lstrip(self, chars: Str | NoneClass | None = None) -> Str:
        return Str(self._value.lstrip(_opt_text(chars, "lstrip")))

    def rstrip(self, chars: Str | NoneClass | None = None) -> Str:
        return Str(self._value.rstrip(_opt_text(chars, "rstrip")))

    def replace(
        self,
        old: Str,
        new: Str,
        count: Int | NoneClass | None = None,
    ) -> Str:
        return Str(
            self._value.replace(
                text_like(old, "replace", "a str", (str,)),
                text_like(new, "replace", "a str", (str,)),
                an_int(count, "replace", "count", -1),
            )
        )

    def split(
        self,
        sep: Str | NoneClass | None = None,
        maxsplit: Int | NoneClass | None = None,
    ) -> List:
        return List(
            *(
                Str(p)
                for p in self._value.split(
                    _opt_text(sep, "split"), max_split(maxsplit, "split")
                )
            )
        )

    def join(self, parts: List) -> Str:
        # Each piece through `text_like`, as the byte twins' `join` does: a
        # non-`Str` part would otherwise answer CPython's `sequence item 0:
        # expected str instance, int found` — a position in a Python sequence,
        # for a message POOP spells `#join`. Nothing is stringified on the way:
        # a refusal, never `str(p)`.
        pieces = [
            text_like(p, "join", "a str", (str,)) for p in a_collection(parts, "join")
        ]
        return Str(self._value.join(pieces))

    # CPython's str.format template substitution. Overrides the
    # inherited Object.format(spec); an f-string is rewritten into a send
    # of this message (ADR 263). The rare
    # "apply a spec to a string" case stays expressible as
    # "{:^10}".format(s).
    def format(self, /, *args: Object, **kwargs: Object) -> Str:
        positional = [as_field(a) for a in args]
        named = {k: as_field(v) for k, v in kwargs.items()}
        return self._fill_template(
            lambda: self._value.format(*positional, **named), len(positional), named
        )

    def format_map(self, mapping: PoopMapping) -> Str:
        """`str.format_map`: the template filled from one mapping.

        The message-shaped spelling of `format(**d)`, and the one that takes a
        mapping whose keys are not all names, asking it for each name as the
        template meets it (ADR 301). The same engine as `format`,
        inside the same guard and rewordings; only the source of the named
        values differs. A positional field (`{0}`) keeps CPython's `Format
        string contains positional fields`, which names nothing POOP forbids.
        """
        named = a_lookup(mapping, "format_map")
        return self._fill_template(
            lambda: self._value.format_map(named), 0, named.names()
        )

    def _fill_template(
        self,
        fill: Callable[[], str],
        positional: int,
        named: Collection[object],
    ) -> Str:
        """Run `fill`, the template engine, behind `format`'s guard and wording.

        `format` and `format_map` share every failure a template can raise, so
        the guard and the four rewordings are written once here. `positional`
        is how many values the template could have indexed, `named` which
        names it could have used — both only for the sentences.
        """
        try:
            # Inside the guard: the unmatched-brace errors are raised by the
            # template parser this runs, not by `fill` below.
            _reject_field_access(self._value)
            return Str(fill())
        except KeyError as exc:
            # A bare repr with nothing to say a lookup failed — the shape
            # `_at.py` closes for a missing dict key.
            reraise_programs_own(exc)
            raise mirrors.KeyError(
                f"the template asks for {exc.args[0]!r}, "
                f"which no argument named{_offered(named)}"
            ) from None
        except IndexError as caught:
            # `Replacement index 0 out of range for positional args tuple`
            # describes Python's calling convention, for a message whose
            # arguments POOP does not describe that way.
            reraise_programs_own(caught)
            raise mirrors.IndexError(
                f"the template asks for more than the {positional} "
                f"{'value' if positional == 1 else 'values'} it was given"
            ) from None
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _template_refusal(exc) from None
        except TypeError as exc:
            # The `TypeError` half, and the one that leaks *out* of the
            # template rather than into it: a receiver that takes no spec at
            # all raises `unsupported format string passed to
            # list.__format__` — a dunder `no_dunder_attribute` will not let a
            # program spell, from a construct the reader wrote with braces.
            # `_template_refusal` words it from `no_format_spec`, as
            # `Object.format` does.
            reraise_programs_own(exc)
            raise _template_refusal(exc) from None

    @staticmethod
    def maketrans(
        x: PoopMapping | Str,
        y: Str | NoneClass | None = None,
        z: Str | NoneClass | None = None,
    ) -> Dict:
        """`str.maketrans`: the table `translate` reads, as a `Dict`.

        Static, as CPython's is, so `str.maketrans(...)` and `"".maketrans(...)`
        both answer. One argument is a mapping of characters or ordinals;
        two or three are strings mapped position by position, the third to
        `none`. The value-level refusals (`the first two maketrans arguments
        must have equal length`, `string keys in translatetable must be of
        length 1`) are CPython's: neither names a construct POOP forbids. The
        type-level one does (`if you give only one argument to maketrans it
        must be a dict`), and `a_mapping` words it.
        """
        if _is_absent(y):
            # The keys are CPython's to check (`keys in translate table must be
            # strings or integers`); the cast says what passes that check.
            table = str.maketrans(
                cast("dict[str | int, object]", a_mapping(x, "maketrans"))
            )
        else:
            frm = text_like(x, "maketrans", "a str", (str,))
            to = text_like(y, "maketrans", "a str", (str,))
            if _is_absent(z):
                table = str.maketrans(frm, to)
            else:
                table = str.maketrans(
                    frm, to, text_like(z, "maketrans", "a str", (str,))
                )
        return to_poop(table)

    def translate(self, table: PoopMapping | List | Tuple | Str) -> Str:
        """`str.translate`: each character looked up by ordinal in `table`.

        A hit of `none` deletes the character, a miss leaves it. The table
        crosses to Python in `translation_table`, since a `Dict` holds `Int`
        keys and CPython reads raw ordinals. A mapped value of the wrong kind
        keeps CPython's `character mapping must return integer, None or str`.
        """
        return Str(self._value.translate(translation_table(table, "translate")))

    def _search(
        self,
        method: Callable[..., int],
        selector: str,
        sub: object,
        start: Int | NoneClass | None,
        end: Int | NoneClass | None,
    ) -> Int:
        """`find` and its four siblings: one guarded call to the native method.

        The bound method rather than a name to `getattr`, so a misspelt
        selector cannot reach the wrong native method.
        """
        try:
            return Int(
                method(
                    a_needle(self, sub, selector, "a str"),
                    a_bound(start, selector, "start"),
                    a_bound(end, selector, "end"),
                )
            )
        except ValueError as exc:
            # Only `index` and `rindex` raise: CPython's `substring not found`
            # / `subsection not found` names neither the receiver nor the
            # value, where every other sequence's `index` names both.
            reraise_programs_own(exc)
            raise no_element_equal_to(self, sub) from None

    def _affix(
        self,
        method: Callable[..., bool],
        selector: str,
        affix: object,
        start: Int | NoneClass | None,
        end: Int | NoneClass | None,
    ) -> Boolean:
        """`startswith` / `endswith`, guarded the way `_search` is."""
        return to_boolean(
            method(
                affix_needle(affix, selector, "a str or a tuple of str", (str,)),
                a_bound(start, selector, "start"),
                a_bound(end, selector, "end"),
            )
        )

    def find(
        self,
        sub: Str,
        start: Int | NoneClass | None = None,
        end: Int | NoneClass | None = None,
    ) -> Int:
        return self._search(self._value.find, "find", sub, start, end)

    def index(
        self,
        sub: Str,
        start: Int | NoneClass | None = None,
        end: Int | NoneClass | None = None,
    ) -> Int:
        return self._search(self._value.index, "index", sub, start, end)

    def count(
        self,
        sub: Str,
        start: Int | NoneClass | None = None,
        end: Int | NoneClass | None = None,
    ) -> Int:
        return self._search(self._value.count, "count", sub, start, end)

    def startswith(
        self,
        prefix: Str | Tuple,
        start: Int | NoneClass | None = None,
        end: Int | NoneClass | None = None,
    ) -> Boolean:
        return self._affix(self._value.startswith, "startswith", prefix, start, end)

    def endswith(
        self,
        suffix: Str | Tuple,
        start: Int | NoneClass | None = None,
        end: Int | NoneClass | None = None,
    ) -> Boolean:
        return self._affix(self._value.endswith, "endswith", suffix, start, end)

    def isalpha(self) -> Boolean:
        return to_boolean(self._value.isalpha())

    def isdigit(self) -> Boolean:
        return to_boolean(self._value.isdigit())

    def isalnum(self) -> Boolean:
        return to_boolean(self._value.isalnum())

    def isspace(self) -> Boolean:
        return to_boolean(self._value.isspace())

    def isupper(self) -> Boolean:
        return to_boolean(self._value.isupper())

    def islower(self) -> Boolean:
        return to_boolean(self._value.islower())

    def casefold(self) -> Str:
        return Str(self._value.casefold())

    def _pad(
        self,
        method: Callable[..., str],
        selector: str,
        width: Int,
        fillchar: Str | NoneClass | None,
    ) -> Str:
        """`center` and its two siblings: one guarded call to the native method."""
        w = an_int(width, selector, "width")
        fill = a_fill(fillchar, selector, "one character", (str,))
        return Str(method(w) if fill is None else method(w, fill))

    def center(self, width: Int, fillchar: Str | NoneClass | None = None) -> Str:
        return self._pad(self._value.center, "center", width, fillchar)

    def encode(
        self,
        encoding: Str | NoneClass | None = None,
        errors: Str | NoneClass | None = None,
    ) -> Bytes:
        return Bytes(
            encoded(
                self._value,
                _unwrap(encoding, "utf-8"),
                _unwrap(errors, None),
            )
        )

    def expandtabs(self, tabsize: Int | NoneClass | None = None) -> Str:
        return Str(self._value.expandtabs(an_int(tabsize, "expandtabs", "tabsize", 8)))

    def isascii(self) -> Boolean:
        return to_boolean(self._value.isascii())

    def isdecimal(self) -> Boolean:
        return to_boolean(self._value.isdecimal())

    def isidentifier(self) -> Boolean:
        return to_boolean(self._value.isidentifier())

    def isnumeric(self) -> Boolean:
        return to_boolean(self._value.isnumeric())

    def isprintable(self) -> Boolean:
        return to_boolean(self._value.isprintable())

    def istitle(self) -> Boolean:
        return to_boolean(self._value.istitle())

    def ljust(self, width: Int, fillchar: Str | NoneClass | None = None) -> Str:
        return self._pad(self._value.ljust, "ljust", width, fillchar)

    def rjust(self, width: Int, fillchar: Str | NoneClass | None = None) -> Str:
        return self._pad(self._value.rjust, "rjust", width, fillchar)

    def zfill(self, width: Int) -> Str:
        return Str(self._value.zfill(an_int(width, "zfill", "width")))

    def partition(self, sep: Str) -> Tuple:
        return Tuple(
            *[
                Str(s)
                for s in self._value.partition(
                    text_like(sep, "partition", "a str", (str,))
                )
            ]
        )

    def rpartition(self, sep: Str) -> Tuple:
        return Tuple(
            *[
                Str(s)
                for s in self._value.rpartition(
                    text_like(sep, "rpartition", "a str", (str,))
                )
            ]
        )

    def removeprefix(self, prefix: Str) -> Str:
        return Str(
            self._value.removeprefix(text_like(prefix, "removeprefix", "a str", (str,)))
        )

    def removesuffix(self, suffix: Str) -> Str:
        return Str(
            self._value.removesuffix(text_like(suffix, "removesuffix", "a str", (str,)))
        )

    def rfind(
        self,
        sub: Str,
        start: Int | NoneClass | None = None,
        end: Int | NoneClass | None = None,
    ) -> Int:
        return self._search(self._value.rfind, "rfind", sub, start, end)

    def rindex(
        self,
        sub: Str,
        start: Int | NoneClass | None = None,
        end: Int | NoneClass | None = None,
    ) -> Int:
        return self._search(self._value.rindex, "rindex", sub, start, end)

    def rsplit(
        self,
        sep: Str | NoneClass | None = None,
        maxsplit: Int | NoneClass | None = None,
    ) -> List:
        return List(
            *(
                Str(s)
                for s in self._value.rsplit(
                    _opt_text(sep, "rsplit"), max_split(maxsplit, "rsplit")
                )
            )
        )

    def splitlines(self, keepends: Boolean | NoneClass | None = None) -> List:
        return List(
            *[Str(s) for s in self._value.splitlines(_unwrap_bool(keepends, False))]
        )

    def __add__(self, other: object) -> Str:
        if not isinstance(other, Str):
            return NotImplemented  # foreign operand -> faithful TypeError
        return Str(self._value + other._value)

    def __mul__(self, other: object) -> Str:
        return repeated(self, other, lambda count: Str(self._value * count))

    def __rmul__(self, other: object) -> Str:
        count = _repeat_count(other)
        if count is NOT_A_COUNT:
            return NotImplemented
        return Str(self._value * count)

    def __mod__(self, values: object) -> Str:
        # `template % values`, printf-style, as in Python (ADR 262): a `tuple`
        # fills the fields in order and a mapping fills `%(name)s`. CPython's
        # refusals (`not enough arguments for format string`) name no
        # construct POOP forbids, so they pass as their mirrors.
        return Str(printf(self._value, values))

    def __hash__(self) -> int:
        return hash(self._value)

    def __str__(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return repr(self._value)
