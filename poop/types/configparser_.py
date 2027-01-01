"""`Configparser`, the injected class that mirrors Python's `configparser` module.

Built as `Zipfile` is
(`doc/adr/0157-configparser-is-an-injected-class-mirroring-the-configparser-module.md`):
its constants and exceptions are attributes, and `ConfigParser`,
`RawConfigParser`, `SectionProxy` and the three interpolations are POOP types
reached through it, which answer the methods Python's have. A parser is read
as a mapping with `at` and `at_put`, as a `Dict` is. Files are read through a
name, a `Path` or an open `File`, with no sandbox (ADR 111).
"""

import configparser
import io
import re
from collections.abc import Iterable, Mapping
from functools import partial
from typing import TYPE_CHECKING, Any, Never, cast, final

from poop.types import mirrors
from poop.types._argument import a_block, a_collection, a_text, an_int, text_like
from poop.types._at import no_key, nothing_to_remove
from poop.types._bridge import to_poop, to_python
from poop.types._error_fields import built, copied, filled, python_s
from poop.types._filelike import filelike
from poop.types._hooked import begun, crossing, past
from poop.types._keyed import _KeyedMixin
from poop.types._live import lent, live
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._raw import _faithful
from poop.types._sentinel import MISSING
from poop.types._shown import shown
from poop.types._taken import entries_of, walked
from poop.types._unequal import programs_own, unequal
from poop.types._unwrap import _is_absent
from poop.types.boolean import Boolean, to_boolean
from poop.types.dict import Dict
from poop.types.exceptions import module_mirror
from poop.types.file import File
from poop.types.float import Float
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as on_disk
from poop.types.re_ import Pattern
from poop.types.sentinel import Sentinel
from poop.types.string import Str
from poop.types.tuple import Tuple
from poop.types.zipfile_ import a_file_name, a_flag

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.exceptions import Mirror
    from poop.types.none import NoneClass

    type Flag = Boolean | bool
    type Text = Str | NoneClass | None

Error = module_mirror(configparser.Error, "Exception", built(configparser.Error))


def _built(native: type[Exception], parent: type[Mirror], *fields: str) -> type[Mirror]:
    return module_mirror(native, parent, built(native, *fields))


NoSectionError = _built(configparser.NoSectionError, Error, "section")
DuplicateSectionError = _built(
    configparser.DuplicateSectionError, Error, "section", "source", "lineno"
)
DuplicateOptionError = _built(
    configparser.DuplicateOptionError, Error, "section", "option", "source", "lineno"
)
NoOptionError = _built(configparser.NoOptionError, Error, "option", "section")
InterpolationError = _built(configparser.InterpolationError, Error, "option", "section")
InterpolationDepthError = _built(
    configparser.InterpolationDepthError, InterpolationError, "option", "section"
)
InterpolationMissingOptionError = _built(
    configparser.InterpolationMissingOptionError,
    InterpolationError,
    "option",
    "section",
    "reference",
)
InterpolationSyntaxError = _built(
    configparser.InterpolationSyntaxError, InterpolationError, "option", "section"
)


def _append(self: BaseException, lineno: object, line: object) -> NoneClass:
    """One more line that broke the syntax, added to the sentence too."""
    twin = python_s(configparser.ParsingError, self)
    twin.append(
        an_int(lineno, "append", "lineno"),
        text_like(line, "append", "a line as a str", (str,)),
    )
    filled(self, twin)
    return none


def _combine(self: BaseException, others: object) -> BaseException:
    twin = python_s(configparser.ParsingError, self)
    twin.combine(
        python_s(configparser.ParsingError, cast("BaseException", other))
        for other in a_collection(others, "combine")
    )
    filled(self, twin)
    return self


ParsingError = module_mirror(
    configparser.ParsingError,
    Error,
    built(
        configparser.ParsingError,
        "source",
        "errors",
        append=_append,
        combine=_combine,
    ),
)
MissingSectionHeaderError = _built(
    configparser.MissingSectionHeaderError,
    ParsingError,
    "source",
    "lineno",
    "line",
    "errors",
)
MultilineContinuationError = _built(
    configparser.MultilineContinuationError,
    ParsingError,
    "source",
    "lineno",
    "line",
    "errors",
)
InvalidWriteError = _built(configparser.InvalidWriteError, Error)
UnnamedSectionDisabledError = _built(configparser.UnnamedSectionDisabledError, Error)

# Most derived first: a failure is raised as the first mirror it is an
# instance of.
_MIRRORS: tuple[tuple[type[Exception], type[Mirror]], ...] = (
    (configparser.MissingSectionHeaderError, MissingSectionHeaderError),
    (configparser.MultilineContinuationError, MultilineContinuationError),
    (configparser.ParsingError, ParsingError),
    (configparser.InterpolationDepthError, InterpolationDepthError),
    (configparser.InterpolationMissingOptionError, InterpolationMissingOptionError),
    (configparser.InterpolationSyntaxError, InterpolationSyntaxError),
    (configparser.InterpolationError, InterpolationError),
    (configparser.NoSectionError, NoSectionError),
    (configparser.DuplicateSectionError, DuplicateSectionError),
    (configparser.DuplicateOptionError, DuplicateOptionError),
    (configparser.NoOptionError, NoOptionError),
    (configparser.InvalidWriteError, InvalidWriteError),
    (configparser.UnnamedSectionDisabledError, UnnamedSectionDisabledError),
    (configparser.Error, Error),
)

# `int('x')` and `float('x')` fail with a sentence that names the call; the
# value it quotes is what POOP's sentence keeps.
_UNREADABLE = re.compile(r": (?P<value>'.*')$")

UNNAMED_SECTION = Sentinel(Str("UNNAMED_SECTION"), Str("<UNNAMED_SECTION>"))


def answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — configparser answers many kinds
    """`fn`'s answer, with a failure raised as its mirror.

    `configparser`'s sentences name the section, the option or the line
    (`No section: 'db'`), never a call, so they pass through unchanged
    (ADR 38). A failure on the disk is worded as `Path`'s are.
    """
    try:
        return on_disk(fn, *args, **kwargs)
    except configparser.Error as exc:
        reraise_programs_own(exc)
        mirror = next(m for native, m in _MIRRORS if isinstance(exc, native))
        raise copied(mirror, exc) from None


def _section(value: object, selector: str, role: str = "section") -> Any:  # noqa: ANN401 — a name, or configparser's own marker
    """A section's name, or `UNNAMED_SECTION`."""
    if value is UNNAMED_SECTION:
        return configparser.UNNAMED_SECTION
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, got {article(type(value).__name__)}"
    )


def _poop_section(native: object) -> Str | Sentinel:
    if native is configparser.UNNAMED_SECTION:
        return UNNAMED_SECTION
    return Str(cast("str", native))


def _texts(value: object, selector: str, role: str) -> tuple[str, ...]:
    return tuple(
        a_text(item, selector, f"{role}'s item", "")
        for item in a_collection(value, selector)
    )


def _mapping(value: object, selector: str, role: str) -> Any:  # noqa: ANN401 — a dict, or a native parser or section
    if _is_absent(value):
        return None
    if isinstance(value, (RawConfigParser, SectionProxy)):
        return value._native
    if (entries := entries_of(value)) is not None:
        # A parser keeps the `str` of each option and value.
        return {shown(key): shown(held) for key, held in entries.items()}
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a dict, got {article(type(value).__name__)}"
    )


def _sections(value: object) -> Any:  # noqa: ANN401 — a dict, or whatever Python is to refuse
    """A mapping of sections, each a mapping of options."""
    if isinstance(value, (RawConfigParser, SectionProxy)):
        return value._native
    entries = entries_of(value)
    if entries is None:
        return to_python(value)
    return {to_python(key): _options(held) for key, held in entries.items()}


def _options(value: object) -> Any:  # noqa: ANN401 — as `_sections`
    if isinstance(value, SectionProxy) or entries_of(value) is not None:
        return _mapping(value, "read_dict", "dictionary")
    return to_python(value)


def _option(value: object, selector: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s option must be a str, got {article(type(value).__name__)}"
    )


def _seen(native: object) -> object:
    """What a parser sends itself, as the program's override reads it."""
    if native is configparser.UNNAMED_SECTION:
        return UNNAMED_SECTION
    if isinstance(native, Mapping):
        return Dict._wrapping(
            {
                cast("Object", _seen(key)): cast("Object", _seen(value))
                for key, value in native.items()
            }
        )
    if isinstance(native, io.TextIOBase):
        return File._of(cast("Any", native), binary=False)
    return to_poop(native)


def _sent(value: object) -> object:
    """What the program's override answers, as `configparser` takes it."""
    if value is UNNAMED_SECTION:
        return configparser.UNNAMED_SECTION
    if isinstance(value, (List, Tuple)):
        return type(to_python(value))(_sent(item) for item in value)
    if isinstance(value, (RawConfigParser, SectionProxy)):
        return value._native
    return to_python(value)


def _get_hook(poop: Any, section: object, option: str, **more: object) -> object:  # noqa: ANN401 — the program's parser
    # A getter with no fallback says so with a marker of its own.
    if more.get("fallback") is getattr(configparser, "_UNSET", None):
        more.pop("fallback", None)
    return _sent(
        poop.get(
            _seen(section),
            Str(option),
            **{name: _seen(value) for name, value in more.items()},
        )
    )


_HOOKS = {
    "optionxform": lambda poop, name: a_text(
        poop.optionxform(Str(name)), "optionxform", "answer", ""
    ),
    "get": _get_hook,
    **{
        name: crossing(name, _seen, _sent)
        for name in (
            "add_section",
            "has_option",
            "has_section",
            "items",
            "options",
            "popitem",
            "read_dict",
            "read_file",
            "remove_option",
            "remove_section",
            "sections",
            "set",
        )
    },
}


def _of_pairs(value: object) -> bool:
    """Whether `value` is what `update` reads: a mapping, or pairs."""
    if isinstance(value, Mapping):
        return True
    return isinstance(value, Iterable) and all(
        isinstance(pair, Iterable) and len(list(pair)) == 2 for pair in list(value)
    )


def _changes(
    selector: str, others: tuple[object, ...], named: dict[str, object]
) -> tuple[list[Any], dict[str, object]]:
    """The arguments of `update`: a mapping or pairs, and keywords."""
    if len(others) > 1:
        raise mirrors.TypeError(
            f"#{selector} takes one mapping or list of pairs, got {len(others)}"
        )
    taken = [
        other._native
        if isinstance(other, (RawConfigParser, SectionProxy))
        else to_python(other)
        for other in others
    ]
    if taken and not _of_pairs(taken[0]):
        raise mirrors.TypeError(
            f"#{selector} expects a mapping or a list of pairs, "
            f"got {article(type(others[0]).__name__)}"
        )
    return taken, {name: to_python(value) for name, value in named.items()}


def _answered[V](got: V, fallback: object, wrap: Callable[[V], Object]) -> object:
    """A getter's answer: the fallback as the program passed it, or `got` wrapped."""
    if fallback is not MISSING and got is fallback:
        return none if fallback is None else fallback
    return wrap(got)


def _number[N](read: Callable[[], N], selector: str, kind: str) -> N:
    """`read`'s number, or POOP's sentence for a value that is not one."""
    try:
        return answer(read)
    except TypeError as caught:
        # An option written with no value (`allow_no_value`) holds `None`.
        reraise_programs_own(caught)
        raise mirrors.ValueError(
            f"#{selector} cannot read None as {article(kind)}"
        ) from None
    except ValueError as exc:
        reraise_programs_own(exc)
        found = _UNREADABLE.search(str(exc))
        if found is None:
            raise
        raise mirrors.ValueError(
            f"#{selector} cannot read {found['value']} as {article(kind)}"
        ) from None


def _value(native: object) -> Object:
    return none if native is None else cast("Object", to_poop(native))


def _text_file(value: object, selector: str, role: str) -> Any:  # noqa: ANN401 — a native text file
    if isinstance(value, File) and not value._binary:
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a file opened as text, "
        f"got {article(type(value).__name__)}"
    )


def _text_lines(value: object) -> Any:  # noqa: ANN401 — a native file, or its lines
    """What `read_file` walks: a file, or any collection of lines."""
    if isinstance(value, File) or (given := walked(value)) is None:
        return _text_file(value, "read_file", "f")
    return (a_text(line, "read_file", "f's line", "") for line in given)


class Interpolation(Object, name="Interpolation"):
    """No interpolation: `Configparser.Interpolation()`, a parser's `interpolation`.

    The hooks a Python subclass overrides (`before_get` and the rest) have no
    POOP form; a parser is handed one of the three as it is.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: configparser.Interpolation
    _native_class: type[configparser.Interpolation] = configparser.Interpolation

    def __init__(self) -> None:
        self._native = type(self)._native_class()

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class BasicInterpolation(Interpolation, name="BasicInterpolation"):
    """`%(name)s` names another option of the section, or of `DEFAULT`."""

    __slots__ = ()

    _native_class = configparser.BasicInterpolation


@final
class ExtendedInterpolation(Interpolation, name="ExtendedInterpolation"):
    """`${section:name}` names an option of any section."""

    __slots__ = ()

    _native_class = configparser.ExtendedInterpolation


def _interpolation(value: object, selector: str) -> object:
    if value is MISSING:
        return configparser.BasicInterpolation()
    if _is_absent(value):
        return None
    if isinstance(value, Interpolation):
        return value._native
    raise mirrors.TypeError(
        f"#{selector}'s interpolation must be an Interpolation, "
        f"got {article(type(value).__name__)}"
    )


@final
class SectionProxy(_KeyedMixin, Object, name="SectionProxy"):
    """A parser's section, read and written as a mapping: `config.at("db")`."""

    __slots__ = ("__weakref__", "_native", "_parser")

    _native: configparser.SectionProxy
    _parser: RawConfigParser

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "SectionProxy has no constructor — a parser answers one to #at"
        )

    @classmethod
    def _of(
        cls, native: configparser.SectionProxy, parser: RawConfigParser
    ) -> SectionProxy:
        proxy = object.__new__(cls)
        proxy._native = native
        proxy._parser = parser
        return proxy

    @property
    def name(self) -> object:
        return _poop_section(self._native.name)

    @property
    def parser(self) -> RawConfigParser:
        return self._parser

    def at(self, key: Str) -> object:
        option = a_text(key, "at", "key", "")
        try:
            return _value(answer(self._native.__getitem__, option))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise no_key(self, option) from None

    def at_put(self, key: Str, value: object) -> object:
        option = a_text(key, "at_put", "key", "")
        answer(
            self._native.__setitem__,
            option,
            self._parser._storable(value, "at_put"),
        )
        return value

    def get(
        self,
        option: Str,
        fallback: object = None,
        *,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
    ) -> object:
        return self._parser.get(
            _poop_section(self._native.name),
            option,
            raw=raw,
            vars=vars,
            fallback=fallback,
        )

    def getint(
        self,
        option: Str,
        fallback: object = None,
        *,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
    ) -> object:
        return self._parser.getint(
            _poop_section(self._native.name),
            option,
            raw=raw,
            vars=vars,
            fallback=fallback,
        )

    def getfloat(
        self,
        option: Str,
        fallback: object = None,
        *,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
    ) -> object:
        return self._parser.getfloat(
            _poop_section(self._native.name),
            option,
            raw=raw,
            vars=vars,
            fallback=fallback,
        )

    def getboolean(
        self,
        option: Str,
        fallback: object = None,
        *,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
    ) -> object:
        return self._parser.getboolean(
            _poop_section(self._native.name),
            option,
            raw=raw,
            vars=vars,
            fallback=fallback,
        )

    def pop(self, key: Str, default: object = MISSING) -> object:
        option = a_text(key, "pop", "key", "")
        if option not in self._native:
            if default is MISSING:
                raise no_key(self, option)
            return default
        return _value(answer(self._native.pop, option))

    def popitem(self) -> Tuple:
        try:
            key, value = answer(self._native.popitem)
        except KeyError as exc:
            reraise_programs_own(exc)
            raise nothing_to_remove(self) from None
        return Tuple(Str(key), _value(value))

    def setdefault(self, key: Str, default: object = None) -> object:
        option = a_text(key, "setdefault", "key", "")
        if option in self._native:
            return self.at(key)
        value = none if _is_absent(default) else default
        self.at_put(key, value)
        return value

    def update(self, /, *others: object, **options: object) -> NoneClass:
        taken, named = _changes("update", others, options)
        answer(self._native.update, *taken, **named)
        return none

    def clear(self) -> NoneClass:
        answer(self._native.clear)
        return none

    def includes(self, key: Str) -> Boolean:
        return to_boolean(a_text(key, "includes", "key", "") in self._native)

    def keys(self) -> List:
        return List(*(Str(k) for k in self._native))

    def values(self) -> List:
        return List(
            *(_value(answer(self._native.__getitem__, k)) for k in self._native)
        )

    def items(self) -> List:
        return List(
            *(
                Tuple(Str(k), _value(answer(self._native.__getitem__, k)))
                for k in self._native
            )
        )

    def len(self) -> Int:
        return Int(len(self._native))

    def __eq__(self, other: object) -> Boolean:
        return _equal(self, other)

    def __hash__(self) -> int:
        raise mirrors.TypeError("unhashable type: 'SectionProxy'")

    def __str__(self) -> str:
        return f"<Section: {self._native.name}>"


def _natives(mapping: Dict) -> dict[object, object]:
    """A `dict`'s entries as Python's, a section among them as the native one."""
    return {
        to_python(key): held._native
        if isinstance(held, SectionProxy)
        else to_python(held)
        for key, held in mapping._data.items()
    }


def _equal(mine: Any, other: object) -> Boolean:  # noqa: ANN401 — a parser or a section
    """A parser or a section, compared with a mapping by what each holds."""
    if not isinstance(other, (RawConfigParser, SectionProxy, Dict)):
        return unequal(other)
    theirs = _natives(other) if isinstance(other, Dict) else other._native
    return to_boolean(answer(lambda: mine._native == theirs))


def _boolean_states(value: object) -> Any:  # noqa: ANN401 — a mapping of `str` to `bool`
    states = _mapping(value, "RawConfigParser", "BOOLEAN_STATES")
    if states is None or not all(
        isinstance(k, str) and isinstance(v, bool) for k, v in states.items()
    ):
        raise mirrors.TypeError(
            "#RawConfigParser's BOOLEAN_STATES must be a dict of strs to bools"
        )
    return lent(value)


def _section_pattern(value: object) -> re.Pattern[str]:
    if not isinstance(value, Pattern) or not isinstance(value._native.pattern, str):
        raise mirrors.TypeError(
            "#RawConfigParser's SECTCRE must be a Pattern of a str, "
            f"got {article(type(value).__name__)}"
        )
    return cast("re.Pattern[str]", value._native)


# What a parser reads off its class, and a program's class writes in its body.
_SETTINGS: Mapping[str, Callable[[object], object]] = {
    "BOOLEAN_STATES": _boolean_states,
    "SECTCRE": _section_pattern,
}


class RawConfigParser(_KeyedMixin, Object, name="RawConfigParser"):
    """A parser that reads values as they are written: no interpolation.

    Read as a mapping of sections, as Python's is: `at` answers a
    `SectionProxy`, `at_put` replaces a section with a `Dict`'s options.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: configparser.RawConfigParser
    _native_class: type[configparser.RawConfigParser] = configparser.RawConfigParser

    def __init__(  # noqa: PLR0913 — configparser's own parameters
        self,
        defaults: object = None,
        allow_no_value: Flag = False,
        *,
        delimiters: object = ("=", ":"),
        comment_prefixes: object = ("#", ";"),
        inline_comment_prefixes: object = None,
        strict: Flag = True,
        empty_lines_in_values: Flag = True,
        default_section: Str | str = configparser.DEFAULTSECT,
        interpolation: object = MISSING,
        allow_unnamed_section: Flag = False,
    ) -> None:
        name = type(self).__name__
        options: dict[str, Any] = {
            "allow_no_value": a_flag(allow_no_value, name, "allow_no_value"),
            "delimiters": _texts(delimiters, name, "delimiters"),
            "comment_prefixes": _texts(comment_prefixes, name, "comment_prefixes"),
            "inline_comment_prefixes": None
            if _is_absent(inline_comment_prefixes)
            else _texts(inline_comment_prefixes, name, "inline_comment_prefixes"),
            "strict": a_flag(strict, name, "strict"),
            "empty_lines_in_values": a_flag(
                empty_lines_in_values, name, "empty_lines_in_values"
            ),
            "default_section": a_text(
                default_section, name, "default_section", configparser.DEFAULTSECT
            ),
            "allow_unnamed_section": a_flag(
                allow_unnamed_section, name, "allow_unnamed_section"
            ),
        }
        if interpolation is not MISSING or type(self) is not RawConfigParser:
            options["interpolation"] = _interpolation(interpolation, name)
        else:
            options["interpolation"] = None
        kind = type(self)
        engine = kind._native_class
        own = {
            setting: read(getattr(self, setting))
            for setting, read in _SETTINGS.items()
            if programs_own(kind, setting)
        }
        if own:
            engine = type(kind.__name__, (engine,), own)
        answer(
            begun(self, engine, _HOOKS),
            _mapping(defaults, name, "defaults"),
            **options,
        )

    # The settings.

    @property
    def BOOLEAN_STATES(self) -> Dict:
        return live(self._native.BOOLEAN_STATES)

    @BOOLEAN_STATES.setter
    def BOOLEAN_STATES(self, value: object) -> None:
        states = _boolean_states(value)
        # An instance attribute shadows the class's table, as in Python.
        self._native.BOOLEAN_STATES = states  # ty: ignore[invalid-attribute-access]

    @property
    def SECTCRE(self) -> Pattern:
        return Pattern._of(self._native.SECTCRE)

    @SECTCRE.setter
    def SECTCRE(self, value: object) -> None:
        # An instance attribute shadows the class's pattern, as in Python.
        self._native.SECTCRE = _section_pattern(value)

    @property
    def default_section(self) -> Str:
        return Str(self._native.default_section)

    @default_section.setter
    def default_section(self, value: object) -> None:
        self._native.default_section = a_text(
            value, type(self).__name__, "default_section", ""
        )

    @property
    def optionxform(self) -> Callable[[object], Str]:
        native = self._native
        # The block the program assigned, else `configparser`'s own: past the
        # method a subclass writes, which reaches this one through `super()`.
        fold = vars(native).get(
            "optionxform", partial(type(self)._native_class.optionxform, native)
        )

        def transform(optionstr: object) -> Str:
            return Str(fold(a_text(optionstr, "optionxform", "optionstr", "")))

        return transform

    @optionxform.setter
    def optionxform(self, value: object) -> None:
        block = a_block(
            value,
            "optionxform",
            "a block over an option's name",
            spelt="lambda option: option.lower()",
        )

        def transform(optionstr: str) -> str:
            return a_text(block(Str(optionstr)), "optionxform", "answer", "")

        # An instance attribute shadows the method, as a Python program's
        # `config.optionxform = str` does.
        self._native.optionxform = transform

    # Sections and options.

    def defaults(self) -> Dict:
        return live(past(self._native).defaults())

    def sections(self) -> List:
        return List(*(_poop_section(s) for s in past(self._native).sections()))

    def add_section(self, section: object) -> NoneClass:
        answer(past(self._native).add_section, _section(section, "add_section"))
        return none

    def has_section(self, section: object) -> Boolean:
        return to_boolean(
            past(self._native).has_section(_section(section, "has_section"))
        )

    def options(self, section: object) -> List:
        return List(
            *(
                Str(o)
                for o in answer(
                    past(self._native).options, _section(section, "options")
                )
            )
        )

    def has_option(self, section: object, option: Str) -> Boolean:
        return to_boolean(
            past(self._native).has_option(
                _section(section, "has_option"), _option(option, "has_option")
            )
        )

    def remove_section(self, section: object) -> Boolean:
        return to_boolean(
            past(self._native).remove_section(_section(section, "remove_section"))
        )

    def remove_option(self, section: object, option: Str) -> Boolean:
        return to_boolean(
            answer(
                past(self._native).remove_option,
                _section(section, "remove_option"),
                _option(option, "remove_option"),
            )
        )

    # Reading.

    def read(self, filenames: object, encoding: Text = None) -> List:
        # One name, or a collection of them, as Python's `read` takes.
        # A path of a program's class is one name, though it may be walked.
        named = pathed(filenames)
        given = None if isinstance(named, PurePath) else walked(named)
        names = [named] if given is None else given
        paths = [a_file_name(n, "read", "filenames") for n in names]
        read = answer(
            past(self._native).read,
            paths,
            None if _is_absent(encoding) else a_text(encoding, "read", "encoding", ""),
        )
        return List(*(Str(str(n)) for n in read))

    def read_file(self, f: object, source: Text = None) -> NoneClass:
        answer(
            past(self._native).read_file,
            _text_lines(f),
            None if _is_absent(source) else a_text(source, "read_file", "source", ""),
        )
        return none

    def read_string(self, string: Str, source: Str | str = "<string>") -> NoneClass:
        answer(
            past(self._native).read_string,
            a_text(string, "read_string", "string", ""),
            a_text(source, "read_string", "source", "<string>"),
        )
        return none

    def read_dict(self, dictionary: object, source: Str | str = "<dict>") -> NoneClass:
        answer(
            past(self._native).read_dict,
            _mapping(dictionary, "read_dict", "dictionary") and _sections(dictionary),
            a_text(source, "read_dict", "source", "<dict>"),
        )
        return none

    # Getting.

    def _get[N](  # noqa: PLR0913, PLR0917 — configparser's own parameters
        self,
        selector: str,
        native: Callable[..., N],
        section: object,
        option: object,
        raw: object,
        vars: object,  # noqa: A002 — configparser's own name
        fallback: object,
    ) -> N | object:
        options: dict[str, Any] = {
            "raw": a_flag(raw, selector, "raw"),
            "vars": _mapping(vars, selector, "vars"),
        }
        if fallback is not MISSING:
            options["fallback"] = fallback
        return answer(
            native, _section(section, selector), _option(option, selector), **options
        )

    def get(
        self,
        section: object,
        option: Str,
        *,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
        fallback: object = MISSING,
    ) -> object:
        got = self._get(
            "get", past(self._native).get, section, option, raw, vars, fallback
        )
        return _answered(got, fallback, _value)

    def getint(
        self,
        section: object,
        option: Str,
        *,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
        fallback: object = MISSING,
    ) -> object:
        got = _number(
            lambda: self._get(
                "getint",
                past(self._native).getint,
                section,
                option,
                raw,
                vars,
                fallback,
            ),
            "getint",
            "int",
        )
        return _answered(got, fallback, lambda n: Int(cast("int", n)))

    def getfloat(
        self,
        section: object,
        option: Str,
        *,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
        fallback: object = MISSING,
    ) -> object:
        got = _number(
            lambda: self._get(
                "getfloat",
                past(self._native).getfloat,
                section,
                option,
                raw,
                vars,
                fallback,
            ),
            "getfloat",
            "float",
        )
        return _answered(got, fallback, lambda n: Float(cast("float", n)))

    def getboolean(
        self,
        section: object,
        option: Str,
        *,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
        fallback: object = MISSING,
    ) -> object:
        got = self._get(
            "getboolean",
            past(self._native).getboolean,
            section,
            option,
            raw,
            vars,
            fallback,
        )
        return _answered(got, fallback, lambda b: to_boolean(cast("bool", b)))

    def items(
        self,
        section: object = MISSING,
        raw: Flag = False,
        vars: object = None,  # noqa: A002 — configparser's own name
    ) -> List:
        if section is MISSING:
            return List(
                *(
                    Tuple(_poop_section(name), SectionProxy._of(proxy, self))
                    for name, proxy in past(self._native).items()
                )
            )
        pairs = answer(
            past(self._native).items,
            _section(section, "items"),
            raw=a_flag(raw, "items", "raw"),
            vars=_mapping(vars, "items", "vars"),
        )
        return List(*(Tuple(Str(k), _value(v)) for k, v in pairs))

    # Writing.

    def _storable(self, value: object, selector: str) -> Any:  # noqa: ANN401 — a raw parser holds any value
        native = None if _is_absent(value) else _faithful(value)
        # A value of `None` stands for an option with no value, which a parser
        # built with `allow_no_value` holds.
        no_value = native is None and getattr(self._native, "_allow_no_value", False)
        if isinstance(self._native, configparser.ConfigParser) and not (
            no_value or isinstance(native, str)
        ):
            raise mirrors.TypeError(
                f"#{selector}'s value must be a str, got {article(type(value).__name__)}"
            )
        return to_python(native)

    def set(self, section: object, option: Str, value: object = None) -> NoneClass:
        answer(
            past(self._native).set,
            _section(section, "set"),
            _option(option, "set"),
            self._storable(value, "set"),
        )
        return none

    def write(self, fp: object, space_around_delimiters: Flag = True) -> NoneClass:
        answer(
            past(self._native).write,
            _text_file(fp, "write", "fp"),
            a_flag(space_around_delimiters, "write", "space_around_delimiters"),
        )
        return none

    # The mapping.

    def at(self, key: object) -> SectionProxy:
        section = _section(key, "at", "key")
        if section not in self._native:
            raise no_key(self, section)
        return SectionProxy._of(self._native[cast("str", section)], self)

    def at_put(self, key: object, value: object) -> object:
        section = _section(key, "at_put", "key")
        answer(
            self._native.__setitem__,
            section,
            _mapping(value, "at_put", "value") or {},
        )
        return value

    def pop(self, key: object, default: object = MISSING) -> object:
        section = _section(key, "pop", "key")
        if section not in self._native:
            if default is MISSING:
                raise no_key(self, section)
            return default
        return SectionProxy._of(answer(self._native.pop, section), self)

    def popitem(self) -> Tuple:
        try:
            name, section = answer(self._native.popitem)
        except KeyError as exc:
            reraise_programs_own(exc)
            raise nothing_to_remove(self) from None
        return Tuple(_poop_section(name), SectionProxy._of(section, self))

    def setdefault(self, key: object, default: object = None) -> object:
        if self.includes(key):
            return self.at(key)
        value = none if _is_absent(default) else default
        self.at_put(key, value)
        return value

    def update(self, /, *others: object, **sections: object) -> NoneClass:
        taken, _ = _changes("update", others, {})
        if taken and isinstance(taken[0], dict):
            taken = [_sections(others[0])]
        named = {name: _options(value) for name, value in sections.items()}
        answer(self._native.update, *taken, **named)
        return none

    def clear(self) -> NoneClass:
        answer(self._native.clear)
        return none

    def __eq__(self, other: object) -> Boolean:
        return _equal(self, other)

    def __hash__(self) -> int:
        raise mirrors.TypeError(f"unhashable type: '{type(self).__name__}'")

    def includes(self, key: object) -> Boolean:
        return to_boolean(_section(key, "includes", "key") in self._native)

    def keys(self) -> List:
        return List(*(_poop_section(s) for s in self._native))

    def values(self) -> List:
        return List(*(SectionProxy._of(s, self) for s in self._native.values()))

    def len(self) -> Int:
        return Int(len(self._native))

    def __str__(self) -> str:
        return f"<{type(self).__name__}>"


@final
class ConfigParser(RawConfigParser, name="ConfigParser"):
    """A parser that interpolates `%(name)s`, and takes only `str` values."""

    __slots__ = ()

    _native_class = configparser.ConfigParser


@final
class Configparser(Object, name="Configparser"):
    """Python's `configparser`, as a class: `Configparser.ConfigParser()`.

    Every name in Python 3.15's `configparser.__all__` but `ConverterMapping`,
    and `Error`, the root of its exceptions.
    `tests/test_types/test_configparser.py` holds the class to it, so a name a
    later Python adds fails the suite instead of going unmirrored.
    """

    __slots__ = ()

    DEFAULTSECT = Str(configparser.DEFAULTSECT)
    MAX_INTERPOLATION_DEPTH = Int(configparser.MAX_INTERPOLATION_DEPTH)
    UNNAMED_SECTION = UNNAMED_SECTION

    ConfigParser = ConfigParser
    RawConfigParser = RawConfigParser
    SectionProxy = SectionProxy
    Interpolation = Interpolation
    BasicInterpolation = BasicInterpolation
    ExtendedInterpolation = ExtendedInterpolation

    Error = Error
    NoSectionError = NoSectionError
    DuplicateSectionError = DuplicateSectionError
    DuplicateOptionError = DuplicateOptionError
    NoOptionError = NoOptionError
    InterpolationError = InterpolationError
    InterpolationDepthError = InterpolationDepthError
    InterpolationMissingOptionError = InterpolationMissingOptionError
    InterpolationSyntaxError = InterpolationSyntaxError
    ParsingError = ParsingError
    MissingSectionHeaderError = MissingSectionHeaderError
    MultilineContinuationError = MultilineContinuationError
    InvalidWriteError = InvalidWriteError
    UnnamedSectionDisabledError = UnnamedSectionDisabledError

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Configparser has no instances — send its functions to the class, "
            "as in Configparser.ConfigParser()"
        )
