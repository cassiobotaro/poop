"""`Template`, `string.Template` as a POOP class.

Reached as `String.Template`
(`doc/adr/0102-string-is-an-injected-class-mirroring-the-string-module.md`).
It wraps a native `string.Template` and answers its methods as messages; the
instance's one field, `template`, is an attribute, as in Python.

The five class attributes, `delimiter`, `idpattern`, `braceidpattern`,
`flags` and `pattern`, are attributes here as in Python, and a program changes
them the way Python's documentation says to: in a subclass's body.
`__init_subclass__` reads them and builds the native class that does the work,
as `string.Template.__init_subclass__` compiles its pattern. `pattern` is a
compiled `Re.Pattern`, and `flags` the `int` behind `Re.IGNORECASE`, as `Re`'s
flags are `int`s. A subclass's body writes `pattern` as a `str` or a compiled
`Pattern`, as Python's takes either.
"""

import collections
import re
import string
from typing import TYPE_CHECKING, Any, ClassVar, cast

from poop.types import mirrors
from poop.types._argument import text_like
from poop.types._bridge import to_python
from poop.types._lookup import a_lookup
from poop.types._message import article
from poop.types._raised import mirrored_value_error, reraise_programs_own
from poop.types._sentinel import MISSING
from poop.types._template_field import as_field
from poop.types._unwrap import _is_absent
from poop.types.boolean import to_boolean
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.re_ import Pattern
from poop.types.string import Str, _offered

if TYPE_CHECKING:
    from collections.abc import Callable

    from poop.types.boolean import Boolean


def _attribute(cls: type[Template], name: str, kind: type) -> object:
    """`cls`'s `name`, crossed to Python, or POOP's refusal of its kind."""
    value = to_python(getattr(cls, name))
    if (isinstance(value, kind) and not isinstance(value, bool)) or (
        value is None and name == "braceidpattern"
    ):
        return value
    expected = "a str or a Pattern" if name == "pattern" else article(kind.__name__)
    raise mirrors.TypeError(
        f"{cls.__name__}.{name} expects {expected}, "
        f"got {article(type(getattr(cls, name)).__name__)}"
    )


def _native_class(cls: type[Template]) -> type[string.Template]:
    """The native `string.Template` subclass behind `cls`'s attributes.

    `pattern` is handed over only when `cls`'s own body wrote one, which is
    the test `string.Template` makes; otherwise it is built from the other
    four, as Python builds it.
    """
    body: dict[str, object] = {
        "delimiter": _attribute(cls, "delimiter", str),
        "idpattern": _attribute(cls, "idpattern", str),
        "braceidpattern": _attribute(cls, "braceidpattern", str),
        "flags": re.RegexFlag(cast("int", _attribute(cls, "flags", int))),
    }
    if "pattern" in cls.__dict__:
        written = cls.__dict__["pattern"]
        body["pattern"] = (
            written._native
            if isinstance(written, Pattern)
            else _attribute(cls, "pattern", str)
        )
    try:
        native = type(cls.__name__, (string.Template,), body)
        # Read now, so a bad pattern is refused where the class is written:
        # CPython compiles a pattern built from `delimiter` on first reading.
        native.pattern  # noqa: B018
    except re.PatternError as exc:
        reraise_programs_own(exc)
        raise mirrors.ValueError(
            f"{cls.__name__}.pattern is not a valid pattern: {exc}"
        ) from None
    return native


class Template(Object, name="Template"):
    """A `$`-substitution template: `String.Template("$who likes $what")`."""

    __slots__ = (
        "__weakref__",
        "_template",
    )

    _kept_on_the_object: ClassVar[frozenset[str]] = frozenset({"template"})

    delimiter: ClassVar[Object] = Str("$")
    idpattern: ClassVar[Object] = Str(string.Template.idpattern)
    braceidpattern: ClassVar[Object] = none
    pattern: ClassVar[Object] = Pattern._of(string.Template.pattern)
    # CPython's `flags` is `None` until its pattern is compiled, then the
    # `re.IGNORECASE` it stands for.
    flags: ClassVar[Object] = Int(int(re.IGNORECASE))
    _native: ClassVar[type[string.Template]] = string.Template

    def __init_subclass__(cls, **kwargs: Any) -> None:  # noqa: ANN401 — passed through to Object's
        super().__init_subclass__(**kwargs)
        cls._native = _native_class(cls)
        cls.pattern = Pattern._of(cls._native.pattern)

    def __init__(self, template: Str) -> None:
        self._template: string.Template = type(self)._native(
            text_like(template, "Template", "a str", (str,))
        )

    @property
    def template(self) -> Str:
        return Str(self._template.template)

    @template.setter
    def template(self, value: Str) -> None:
        self._template.template = text_like(value, "template", "a str", (str,))

    def substitute(self, mapping: Object | MISSING = MISSING, /, **kws: Object) -> Str:
        return self._fill(self._template.substitute, "substitute", mapping, kws)

    def safe_substitute(
        self, mapping: Object | MISSING = MISSING, /, **kws: Object
    ) -> Str:
        return self._fill(
            self._template.safe_substitute, "safe_substitute", mapping, kws
        )

    def is_valid(self) -> Boolean:
        return to_boolean(self._template.is_valid())

    def get_identifiers(self) -> List:
        return List(*(Str(name) for name in self._template.get_identifiers()))

    def _fill(
        self,
        fill: Callable[..., str],
        selector: str,
        mapping: object,
        kws: dict[str, Object],
    ) -> Str:
        """`fill` over the mapping and the keywords, keywords winning, as in Python.

        A placeholder no value names answers `KeyError` with the sentence
        `str.format` answers for a missing name; CPython's is the bare name.
        An invalid placeholder keeps CPython's `Invalid placeholder in string:
        line 1, col 5`, which names nothing POOP forbids.
        """
        named: dict[str, object] = {name: as_field(v) for name, v in kws.items()}
        offered: list[object] = list(named)
        values: Any = named
        if not (mapping is MISSING or _is_absent(mapping)):
            lookup = a_lookup(mapping, selector)
            offered += lookup.names()
            values = collections.ChainMap(named, cast("dict[str, object]", lookup))
        try:
            return Str(fill(values))
        except KeyError as exc:
            reraise_programs_own(exc)
            raise mirrors.KeyError(
                f"the template asks for {exc.args[0]!r}, which no argument named"
                f"{_offered(offered)}"
            ) from None
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrored_value_error(exc) from None
