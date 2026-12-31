"""`Html.entities`: Python's `html.entities`, as a class held by `Html`.

Its four tables are Python's own, seen as POOP dicts
(`doc/adr/0361-html-holds-parser-and-entities.md`).
"""

import html.entities
from typing import TYPE_CHECKING, Never, final

from poop.types import mirrors
from poop.types._live import live
from poop.types.object import Object

if TYPE_CHECKING:
    from poop.types.dict import Dict


@final
class EntitiesModule(Object, name="Html.entities"):
    """Python's `html.entities`, as a class: `Html.entities.html5.at("eacute;")`."""

    __slots__ = ()

    html5: Dict = live(html.entities.html5)
    name2codepoint: Dict = live(html.entities.name2codepoint)
    codepoint2name: Dict = live(html.entities.codepoint2name)
    entitydefs: Dict = live(html.entities.entitydefs)

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "Html.entities has no instances — read its tables off the class, "
            'as in Html.entities.html5.at("eacute;")'
        )
