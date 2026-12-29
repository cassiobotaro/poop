"""`Formatter`, `string.Formatter` as a POOP class.

Reached as `String.Formatter`
(`doc/adr/0102-string-is-an-injected-class-mirroring-the-string-module.md`).
Python's `Formatter` exists to be subclassed: `vformat` drives the template
and calls `parse`, `get_field`, `get_value`, `check_unused_args`,
`convert_field` and `format_field`, any of which a subclass overrides. Here
each of those is a message, and `vformat` runs CPython's own engine through
`_Engine`, a native `string.Formatter` whose hooks send the messages back to
the POOP object, so a program's override answers where Python's would.

A field that reaches an attribute or an item (`{0.real}`, `{0[1]}`) is refused
in `get_field`, as `str.format` refuses it: the template is data no validator
reads.
"""

import builtins
import string
from _string import formatter_field_name_split  # ty: ignore[import-not-found] — CPython's own, which `string.Formatter` uses
from typing import TYPE_CHECKING, Any, cast, override

from poop.types import mirrors
from poop.types._argument import a_collection, text_like
from poop.types._bridge import to_poop, to_python
from poop.types._lookup import a_lookup
from poop.types._raised import reraise_programs_own
from poop.types._template_field import as_field
from poop.types._unwrap import _is_absent
from poop.types.int import Int
from poop.types.none import none
from poop.types.object import Object
from poop.types.string import (
    Str,
    _offered,
    _template_refusal,
    reject_private_field,
)
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping, Sequence

    from poop.types.list import List
    from poop.types.none import NoneClass
    from poop.types.set import Set


def _text(value: object, selector: str) -> str:
    return text_like(value, selector, "a str", (str,))


def _optional_text(value: object, selector: str) -> str | None:
    return None if _is_absent(value) else _text(value, selector)


_CONVERSIONS: dict[str, Callable[[object], str]] = {
    "s": str,
    "r": repr,
    "a": builtins.ascii,
}


class _Engine(string.Formatter):
    """CPython's engine, with every hook sent to `owner` as a message.

    The values travel through the engine as POOP objects; only the strings it
    parses and joins are native.
    """

    def __init__(self, owner: Formatter) -> None:
        self._owner = owner

    @override
    def parse(
        self, format_string: str
    ) -> Iterable[tuple[str, str | None, str | None, str | None]]:
        answered = self._owner.parse(Str(format_string))
        return [
            (
                _text(literal, "parse"),
                _optional_text(field, "parse"),
                _optional_text(spec, "parse"),
                _optional_text(conversion, "parse"),
            )
            for literal, field, spec, conversion in (
                a_collection(entry, "parse")
                for entry in a_collection(answered, "parse")
            )
        ]

    @override
    def get_field(
        self, field_name: str, args: Sequence[object], kwargs: Mapping[str, object]
    ) -> tuple[object, object]:
        answered = self._owner.get_field(
            Str(field_name), to_poop(tuple(args)), cast("Object", kwargs)
        )
        value, key = a_collection(answered, "get_field")
        return value, to_python(key)

    @override
    def check_unused_args(
        self,
        used_args: set[int | str],
        args: Sequence[object],
        kwargs: Mapping[str, object],
    ) -> None:
        self._owner.check_unused_args(
            to_poop(set(used_args)), to_poop(tuple(args)), cast("Object", kwargs)
        )

    @override
    def convert_field(self, value: object, conversion: str | None) -> object:
        return self._owner.convert_field(
            value, none if conversion is None else Str(conversion)
        )

    @override
    def format_field(self, value: object, format_spec: str) -> str:
        return _text(self._owner.format_field(value, Str(format_spec)), "format_field")


class Formatter(Object, name="Formatter"):
    """Python's custom string formatting: `String.Formatter().format("{}", 1)`."""

    __slots__ = ("__weakref__",)

    def format(self, format_string: Str, /, *args: Object, **kwargs: Object) -> Str:
        return self.vformat(format_string, Tuple(*args), to_poop(kwargs))

    def vformat(self, format_string: Str, args: Object, kwargs: Object) -> Str:
        template = _text(format_string, "vformat")
        positional = tuple(a_collection(args, "vformat"))
        a_lookup(kwargs, "vformat")
        try:
            # The mapping itself, which the engine only hands back to the
            # hooks: `get_value` asks it for each name (ADR 301).
            named = cast("Mapping[str, object]", kwargs)
            return Str(_Engine(self).vformat(template, positional, named))
        except (ValueError, TypeError) as exc:
            reraise_programs_own(exc)
            raise _template_refusal(exc) from None

    def parse(self, format_string: Str) -> List:
        template = _text(format_string, "parse")
        try:
            return to_poop(list(string.Formatter().parse(template)))
        except ValueError as exc:
            reraise_programs_own(exc)
            raise _template_refusal(exc) from None

    def get_field(self, field_name: Str, args: Object, kwargs: Object) -> Tuple:
        # As Python's: the first name through `get_value`, then each `.name`
        # and `[key]` in turn, except a name that starts with `_` (ADR 262).
        field = _text(field_name, "get_field")
        reject_private_field(field)
        first, rest = formatter_field_name_split(field)
        key: Object = Int(first) if isinstance(first, int) else Str(first)
        value: Any = self.get_value(key, args, kwargs)
        for is_attribute, name in rest:
            value = (
                builtins.getattr(value, str(name))
                if is_attribute
                else value.at(to_poop(name))
            )
        return to_poop((value, key))

    def get_value(self, key: Object, args: Object, kwargs: Object) -> object:
        raw = to_python(key)
        if isinstance(raw, int) and not isinstance(raw, bool):
            values = tuple(a_collection(args, "get_value"))
            if not 0 <= raw < len(values):
                raise mirrors.IndexError(
                    f"the template asks for more than the {len(values)} "
                    f"{'value' if len(values) == 1 else 'values'} it was given"
                )
            return values[raw]
        name = _text(key, "get_value")
        named = a_lookup(kwargs, "get_value")
        try:
            return named.read(Str(name))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.KeyError(
                f"the template asks for {name!r}, which no argument named"
                f"{_offered(named.names())}"
            ) from None

    def check_unused_args(
        self, used_args: Set, args: Object, kwargs: Object
    ) -> NoneClass:
        del used_args, args, kwargs
        return none

    def format_field(self, value: object, format_spec: Str) -> Str:
        try:
            return Str(
                builtins.format(as_field(value), _text(format_spec, "format_field"))
            )
        except (ValueError, TypeError) as exc:
            reraise_programs_own(exc)
            raise _template_refusal(exc) from None

    def convert_field(
        self, value: object, conversion: Str | NoneClass | None
    ) -> object:
        if _is_absent(conversion):
            return value
        code = _text(conversion, "convert_field")
        native = as_field(value)
        # CPython's `Unknown conversion specifier x` names a "specifier" for
        # what POOP's template calls a conversion.
        convert = _CONVERSIONS.get(code)
        if convert is None:
            raise mirrors.ValueError(
                f"#convert_field expects the conversion 's', 'r' or 'a', got {code!r}"
            )
        return Str(convert(native))
