"""`Html.parser`: Python's `html.parser`, as a class held by `Html`.

`HTMLParser` wraps Python's, which finds the tags and sends the program's
object the `handle_*` messages its class overrides
(`doc/adr/0361-html-holds-parser-and-entities.md`).
"""

import html.parser
from typing import TYPE_CHECKING, Any, Never, final

from poop.types import mirrors
from poop.types._bridge import to_poop, to_python
from poop.types._hooked import crossing, past
from poop.types._settings import Setting, opened
from poop.types._unwrap import _unwrap_bool
from poop.types.none import none
from poop.types.object import Object
from poop.types.text_wrapper import a_str
lazy from poop.types.string import Str

if TYPE_CHECKING:
    from poop.types.boolean import Boolean
    from poop.types.list import List
    from poop.types.none import NoneClass
    from poop.types.tuple import Tuple

_PARSER = html.parser.HTMLParser

# What Python's parser sends itself, and a program overrides.
_HOOKS = {
    name: crossing(name)
    for name in (
        "clear_cdata_mode",
        "handle_charref",
        "handle_comment",
        "handle_data",
        "handle_decl",
        "handle_endtag",
        "handle_entityref",
        "handle_pi",
        "handle_startendtag",
        "handle_starttag",
        "reset",
        "set_cdata_mode",
        "unknown_decl",
    )
}


def _as_python(value: object, _name: str) -> object:
    return to_python(value)


def _a_text(value: object, name: str) -> str:
    return a_str(value, name)


class HTMLParser(Object, name="HTMLParser"):
    """Reads HTML, and sends itself a message for each thing it finds.

    A program extends it and overrides the `handle_*` messages it cares about.
    """

    __slots__ = ("__weakref__", "_native")

    _native: Any

    # The elements whose content is text and holds no tag. In the second pair,
    # a character reference still counts.
    CDATA_CONTENT_ELEMENTS = Setting(
        "CDATA_CONTENT_ELEMENTS", _as_python, to_poop(_PARSER.CDATA_CONTENT_ELEMENTS)
    )
    RCDATA_CONTENT_ELEMENTS = Setting(
        "RCDATA_CONTENT_ELEMENTS", _as_python, to_poop(_PARSER.RCDATA_CONTENT_ELEMENTS)
    )

    def __init__(
        self,
        *,
        convert_charrefs: Boolean | None = None,
        scripting: Boolean | None = None,
    ) -> None:
        opened(self, _PARSER, _HOOKS)(
            convert_charrefs=_unwrap_bool(convert_charrefs, True),
            scripting=_unwrap_bool(scripting, False),
        )

    convert_charrefs = Setting("convert_charrefs", _as_python)
    scripting = Setting("scripting", _as_python)
    rawdata = Setting("rawdata", _a_text)
    lasttag = Setting("lasttag", _as_python)
    cdata_elem = Setting("cdata_elem", _as_python)
    lineno = Setting("lineno", _as_python)
    offset = Setting("offset", _as_python)

    def feed(self, data: Str) -> NoneClass:
        past(self._native).feed(a_str(data, "feed"))
        return none

    def close(self) -> NoneClass:
        past(self._native).close()
        return none

    def reset(self) -> NoneClass:
        past(self._native).reset()
        return none

    def getpos(self) -> Tuple:
        return to_poop(past(self._native).getpos())

    def get_starttag_text(self) -> Str | NoneClass:
        return to_poop(past(self._native).get_starttag_text())

    def set_cdata_mode(
        self, elem: Str, *, escapable: Boolean | None = None
    ) -> NoneClass:
        past(self._native).set_cdata_mode(
            a_str(elem, "set_cdata_mode"), escapable=_unwrap_bool(escapable, False)
        )
        return none

    def clear_cdata_mode(self) -> NoneClass:
        past(self._native).clear_cdata_mode()
        return none

    def handle_startendtag(self, tag: Str, attrs: List) -> NoneClass:
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)
        return none

    def handle_starttag(self, tag: Str, attrs: List) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none

    def handle_endtag(self, tag: Str) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none

    def handle_data(self, data: Str) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none

    def handle_entityref(self, name: Str) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none

    def handle_charref(self, name: Str) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none

    def handle_comment(self, data: Str) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none

    def handle_decl(self, decl: Str) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none

    def handle_pi(self, data: Str) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none

    def unknown_decl(self, data: Str) -> NoneClass:  # noqa: ARG002 — Python's signature
        return none


@final
class ParserModule(Object, name="Html.parser"):
    """Python's `html.parser`, as a class: `class Links(Html.parser.HTMLParser)`."""

    __slots__ = ()

    HTMLParser = HTMLParser

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Html.parser has no instances — extend its class, "
            "as in class Links(Html.parser.HTMLParser)"
        )
