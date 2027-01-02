"""`ElementTree`, the injected class that mirrors `xml.etree.ElementTree`.

Built as `Re` is
(`doc/adr/0144-elementtree-is-an-injected-class-mirroring-xml-etree-elementtree.md`
and, for `XMLPullParser`, `doc/adr/0370-elementtree-holds-xmlpullparser.md`):
the module's functions are messages of the class, under their names and with
their parameters, and what they answer is POOP's. An `Element` answers the
methods of Python's `Element`, and its `tag`, `text`, `tail` and `attrib` are
attributes, assigned as in Python (ADR 114). A file is read and written as
`Path` reaches the disk (ADR 111), by name, by path or through an open `File`.

Parsing goes through CPython's `expat`, which refuses an entity that expands
past its amplification limit (the "billion laughs") and never fetches an
external entity, so a document from elsewhere is parsed as Python parses it.
"""

import io
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, Never, final
lazy from collections.abc import Iterator

from poop.types import mirrors
from poop.types._argument import an_int
from poop.types._at import indexing, nothing_to_remove
from poop.types._bridge import to_poop, to_python
from poop.types._error_fields import copied, field
from poop.types._filelike import filelike
from poop.types._hooked import begun, crossing, past
from poop.types._iterable_mixin import _IterableMixin
from poop.types._iterator_base import _IteratorBase
from poop.types._live import adopted, lent, live
from poop.types._message import article
from poop.types._pathlike import pathed
from poop.types._raised import reraise_programs_own
from poop.types._raw import BUFFERS, _faithful
from poop.types._taken import entered, walked
from poop.types._unequal import unequal
from poop.types._unwrap import _is_absent, _unwrap_bool
from poop.types._wrappers import Wrappers
from poop.types.boolean import to_boolean
from poop.types.dict import Dict
from poop.types.exceptions import PoopExcMeta, module_mirror
from poop.types.file import File
from poop.types.frozen_dict import FrozenDict
from poop.types.generator import Generator
from poop.types.int import Int
from poop.types.list import List
from poop.types.none import none
from poop.types.object import Object
from poop.types.path_ import PurePath
from poop.types.path_ import answer as _disk
from poop.types.slice import Slice, _resolve_py_slice
from poop.types.string import Str
from poop.types.tuple import Tuple

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Generator as NativeGenerator

    from poop.types._index import Index
    from poop.types.boolean import Boolean
    from poop.types.bytes import Bytes
    from poop.types.none import NoneClass

    type Flag = Boolean | NoneClass | None

# Gradual on purpose: typeshed's `ElementTree` types every text as `str`, and
# what a POOP value holds is known only when it runs.
_ET: Any = ET

# `xml.etree.ElementTree.ParseError`, reached as `ElementTree.ParseError`
# only. Python derives it from `SyntaxError`, which POOP does not mirror.
ParseError = module_mirror(
    ET.ParseError,
    "Exception",
    {"code": field("code"), "position": field("position")},
)


def _kind(value: object) -> str:
    return article(type(value).__name__)


def _answer(fn: Callable[..., Any], *args: object, **kwargs: object) -> Any:  # noqa: ANN401 — the answer is the native's
    """`fn`'s answer, with a refusal of `ElementTree`'s raised as its mirror.

    A failure on the disk is `Path`'s to word. `ElementTree`'s own sentences
    (`syntax error: line 1, column 0`, `cannot serialize 1 (type int)`) name
    no construct POOP forbids, so they pass through unchanged (ADR 38). A POOP
    exception passes through untouched.
    """
    try:
        return _disk(fn, *args, **kwargs)
    except ET.ParseError as exc:
        reraise_programs_own(exc)
        raise copied(ParseError, exc) from None
    except Exception as exc:
        if isinstance(type(exc), PoopExcMeta):
            raise
        for native, mirror in (
            (TypeError, mirrors.TypeError),
            (KeyError, mirrors.KeyError),
            (LookupError, mirrors.LookupError),
            (SyntaxError, mirrors.ValueError),
        ):
            if isinstance(exc, native):
                raise mirror(str(exc)) from None
        raise


def _native(value: object) -> Any:  # noqa: ANN401 — what the tree holds
    """The Python value behind a POOP value, for a tree to hold."""
    if _is_absent(value):
        return None
    return lent(value)


def _a_str(value: object, selector: str, role: str) -> str:
    raw = _faithful(value)
    if isinstance(raw, str):
        return raw
    raise mirrors.TypeError(f"#{selector}'s {role} must be a str, got {_kind(value)}")


def _an_element(value: object, selector: str, role: str = "element") -> ET.Element[Any]:
    if isinstance(value, Element):
        return value._native
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be an Element, got {_kind(value)}"
    )


def _attributes(value: object, extra: dict[str, object], selector: str) -> dict:
    """`attrib` and the keyword attributes, as one native `dict` of `str`."""
    attrib: dict[object, object] = {}
    if not _is_absent(value):
        if not isinstance(value, (Dict, FrozenDict)):
            raise mirrors.TypeError(
                f"#{selector}'s attrib must be a dict, got {_kind(value)}"
            )
        attrib = {to_python(k): lent(v) for k, v in value.items()}
    return attrib | {k: _native(v) for k, v in extra.items()}


def _namespaces(value: object, selector: str) -> dict | None:
    if _is_absent(value):
        return None
    if (entries := entered(value)) is not None:
        return entries
    raise mirrors.TypeError(
        f"#{selector}'s namespaces must be a dict, got {_kind(value)}"
    )


def _source(value: object, selector: str, role: str = "source") -> object:
    """A document to read: a file name, a path, or a `File` open for reading."""
    value = pathed(value)
    if isinstance(value, PurePath):
        return value._native
    if isinstance(value, File):
        return value._file
    if (own := filelike(value)) is not None:
        return own
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s {role} must be a str, a path or a file, got {_kind(value)}"
    )


def _document(value: object, selector: str) -> str | bytes:
    raw = _faithful(value)
    if isinstance(raw, str | bytes):
        return raw
    raise mirrors.TypeError(
        f"#{selector}'s text must be a str or a bytes, got {_kind(value)}"
    )


def _optional_str(value: object, selector: str, role: str) -> str | None:
    return None if _is_absent(value) else _a_str(value, selector, role)


def _poop(value: object) -> Any:  # noqa: ANN401 — whatever the tree held
    """A value read off a tree, as POOP's: an element, a text, or `none`."""
    if isinstance(value, ET.Element):
        return Element._of(value)
    return to_poop(value)


def _texts(values: Iterable[object]) -> List:
    return List(*(_poop(v) for v in values))


# --- the element --------------------------------------------------------------


@final
class ElementIterator(_IteratorBase[Any], name="element_iterator"):
    """What `iter`, `iterfind` and `itertext` answer: elements or texts, in order."""

    __slots__ = ()


_ELEMENTS: Wrappers[Element] = Wrappers()


@final
class Element(_IterableMixin["Element"], Object, name="Element"):
    """Python's `Element`: `ElementTree.Element("item", id="1")`.

    A collection of its children, in order: `e.len()`, `e.at(0)` and every
    collection message walk them, as `len(e)`, `e[0]` and `for child in e` do
    in Python. `find` is Python's, which takes a path, not the collection
    message that takes a block.
    """

    __slots__ = ("__weakref__", "_native")

    _native: Any

    def __init__(self, tag: Str, /, attrib: object = None, **extra: object) -> None:
        self._native = _answer(
            _ET.Element, _native(tag), _attributes(attrib, extra, "Element")
        )
        _ELEMENTS.keep(self._native, self)

    @classmethod
    def _of(cls, native: Any) -> Element:  # noqa: ANN401 — any CPython element
        def build() -> Element:
            element = object.__new__(cls)
            element._native = native
            return element

        return _ELEMENTS.of(native, build)

    def __iter__(self) -> Iterator[Element]:
        return map(Element._of, self._native)

    # --- attributes, read and assigned as Python's are ---

    @property
    def tag(self) -> object:
        tag = self._native.tag
        if tag is ET.Comment:
            return ElementTree.Comment
        if tag is ET.ProcessingInstruction:
            return ElementTree.ProcessingInstruction
        return _poop(tag)

    @tag.setter
    def tag(self, value: object) -> None:
        self._native.tag = _native(value)

    @property
    def text(self) -> object:
        return _poop(self._native.text)

    @text.setter
    def text(self, value: object) -> None:
        self._native.text = _native(value)

    @property
    def tail(self) -> object:
        return _poop(self._native.tail)

    @tail.setter
    def tail(self, value: object) -> None:
        self._native.tail = _native(value)

    @property
    def attrib(self) -> Dict:
        return live(self._native.attrib)

    @attrib.setter
    def attrib(self, value: object) -> None:
        if not isinstance(value, Dict):
            raise mirrors.TypeError(
                f"Element's attrib must be a dict, got {_kind(value)}"
            )
        self._native.attrib = adopted(value)

    # --- the children, as a collection ---

    def len(self) -> Int:
        return Int(len(self._native))

    def __len__(self) -> int:
        return len(self._native)

    def at(self, index: Int | Slice) -> Element | List:
        if isinstance(index, Slice):
            return _texts(self._native[index._checked_py_slice()])
        with indexing(self, self._native, index):
            return Element._of(self._native[an_int(index, "at", "index")])

    def slice(
        self,
        start_or_slice: Index | Slice | NoneClass | None,
        stop: Index | NoneClass | None = None,
        step: Index | NoneClass | None = None,
    ) -> List:
        return _texts(self._native[_resolve_py_slice(start_or_slice, stop, step)])

    def reversed(self) -> List:
        return _texts(reversed(self._native))

    def at_put(self, index: Int, element: Element) -> Element:
        child = _an_element(element, "at_put")
        with indexing(self, self._native, index, "at_put"):
            self._native[an_int(index, "at_put", "index")] = child
        return self

    def includes(self, element: object) -> Boolean:
        return to_boolean(
            isinstance(element, Element)
            and any(child is element._native for child in self._native)
        )

    # --- Python's methods ---

    def append(self, subelement: Element) -> NoneClass:
        self._native.append(_an_element(subelement, "append", "subelement"))
        return none

    def extend(self, elements: object) -> NoneClass:
        if not isinstance(elements, Iterable):
            raise mirrors.TypeError(
                f"#extend's elements must be a collection, got {_kind(elements)}"
            )
        self._native.extend([_an_element(e, "extend") for e in elements])
        return none

    def insert(self, index: Int, subelement: Element) -> NoneClass:
        self._native.insert(
            an_int(index, "insert", "index"),
            _an_element(subelement, "insert", "subelement"),
        )
        return none

    def remove(self, subelement: Element) -> NoneClass:
        native = _an_element(subelement, "remove", "subelement")
        try:
            self._native.remove(native)
        except ValueError as exc:
            reraise_programs_own(exc)
            raise mirrors.ValueError(
                "#remove's subelement is not a child of this element"
            ) from None
        return none

    def pop(self, index: object = None) -> Element:
        """The child at `index`, the last by default, taken out.

        `ElementTree.Element` writes this as `del e[i]`, which POOP spells
        `pop` on every sequence.
        """
        children = self._native
        if _is_absent(index):
            if not len(children):
                raise nothing_to_remove(self, "IndexError")
            index = Int(-1)
        with indexing(self, children, index, "pop"):
            child = children[an_int(index, "pop", "index")]
            del children[an_int(index, "pop", "index")]
        return Element._of(child)

    def clear(self) -> NoneClass:
        self._native.clear()
        return none

    def get(self, key: Str, default: object = None) -> object:
        value = self._native.get(_a_str(key, "get", "key"))
        if value is None:
            return none if _is_absent(default) else default
        return _poop(value)

    def set(self, key: Str, value: object) -> NoneClass:
        self._native.set(_a_str(key, "set", "key"), _native(value))
        return none

    def keys(self) -> List:
        return _texts(self._native.keys())

    def items(self) -> List:
        return List(*(Tuple(_poop(k), _poop(v)) for k, v in self._native.items()))

    def find(self, path: Str, namespaces: object = None) -> Element | NoneClass:
        found = _answer(
            self._native.find,
            _a_str(path, "find", "path"),
            _namespaces(namespaces, "find"),
        )
        return none if found is None else Element._of(found)

    def findall(self, path: Str, namespaces: object = None) -> List:
        return _texts(
            _answer(
                self._native.findall,
                _a_str(path, "findall", "path"),
                _namespaces(namespaces, "findall"),
            )
        )

    def findtext(
        self, path: Str, default: object = None, namespaces: object = None
    ) -> object:
        found = _answer(
            self._native.findtext,
            _a_str(path, "findtext", "path"),
            None,
            _namespaces(namespaces, "findtext"),
        )
        if found is None:
            return none if _is_absent(default) else default
        return _poop(found)

    def iter(self, tag: object = None) -> ElementIterator:
        return ElementIterator(
            map(Element._of, self._native.iter(_optional_str(tag, "iter", "tag")))
        )

    def iterfind(self, path: Str, namespaces: object = None) -> ElementIterator:
        natives = _answer(
            self._native.iterfind,
            _a_str(path, "iterfind", "path"),
            _namespaces(namespaces, "iterfind"),
        )
        return ElementIterator(map(Element._of, natives))

    def itertext(self) -> ElementIterator:
        return ElementIterator(map(Str, self._native.itertext()))

    def makeelement(self, tag: Str, attrib: object) -> Element:
        return Element._of(
            self._native.makeelement(
                _native(tag), _attributes(attrib, {}, "makeelement")
            )
        )

    def __eq__(self, other: object) -> Boolean:
        if not isinstance(other, Element):
            return unequal(other)
        return to_boolean(other._native is self._native)

    def __hash__(self) -> int:
        return id(self._native)

    def __str__(self) -> str:
        return repr(self._native)


# --- the tree -----------------------------------------------------------------


def _tree_root(value: object, selector: str) -> ET.Element[Any] | ET.ElementTree:
    if isinstance(value, Tree):
        return value._native
    return _an_element(value, selector, "tree")


def _target(value: object, selector: str) -> object:
    """A place to write: a file name, a path, or a `File` open for writing."""
    return _source(value, selector, "file")


def _read_from(native: Any) -> object:  # noqa: ANN401 — a name, a path or a file
    """`_source` the other way: the document a tree is made with."""
    if isinstance(native, io.IOBase):
        return File._of(native, binary=not isinstance(native, io.TextIOBase))
    return to_poop(native)


def _parsed(root: object) -> object:
    return root._native if isinstance(root, Element) else to_python(root)


# Making a tree with a file parses it.
_HOOKS = {
    "parse": crossing("parse", _read_from, _parsed),
    "write": crossing("write", _read_from),
}


@final
class Tree(Object, name="ElementTree"):
    """Python's `ElementTree.ElementTree`: a whole document, around its root.

    `ElementTree.parse` answers one, and `ElementTree.ElementTree(root)` builds
    one around an element, to `write` it.
    """

    __slots__ = (
        "__weakref__",
        "_native",
    )

    _native: ET.ElementTree

    def __init__(self, element: object = None, file: object = None) -> None:
        root = None if _is_absent(element) else _an_element(element, "ElementTree")
        source = None if _is_absent(file) else _source(file, "ElementTree", "file")
        _answer(begun(self, _ET.ElementTree, _HOOKS), root, source)

    @classmethod
    def _of(cls, native: ET.ElementTree) -> Tree:
        tree = object.__new__(cls)
        tree._native = native
        return tree

    def getroot(self) -> Element | NoneClass:
        root = past(self._native).getroot()
        return none if root is None else Element._of(root)

    def parse(self, source: object, parser: object = None) -> Element:
        if not _is_absent(parser):
            raise mirrors.TypeError(
                "#parse's parser must be none: ElementTree holds no parser class"
            )
        return Element._of(_answer(past(self._native).parse, _source(source, "parse")))

    def find(self, path: Str, namespaces: object = None) -> Element | NoneClass:
        found = _answer(
            past(self._native).find,
            _a_str(path, "find", "path"),
            _namespaces(namespaces, "find"),
        )
        return none if found is None else Element._of(found)

    def findall(self, path: Str, namespaces: object = None) -> List:
        return _texts(
            _answer(
                past(self._native).findall,
                _a_str(path, "findall", "path"),
                _namespaces(namespaces, "findall"),
            )
        )

    def findtext(
        self, path: Str, default: object = None, namespaces: object = None
    ) -> object:
        found = _answer(
            past(self._native).findtext,
            _a_str(path, "findtext", "path"),
            None,
            _namespaces(namespaces, "findtext"),
        )
        if found is None:
            return none if _is_absent(default) else default
        return _poop(found)

    def iter(self, tag: object = None) -> ElementIterator:
        natives = _answer(past(self._native).iter, _optional_str(tag, "iter", "tag"))
        return ElementIterator(map(Element._of, natives))

    def iterfind(self, path: Str, namespaces: object = None) -> ElementIterator:
        natives = _answer(
            past(self._native).iterfind,
            _a_str(path, "iterfind", "path"),
            _namespaces(namespaces, "iterfind"),
        )
        return ElementIterator(map(Element._of, natives))

    def write(  # noqa: PLR0913 — Python's signature
        self,
        file_or_filename: object,
        encoding: object = None,
        xml_declaration: Flag = None,
        default_namespace: object = None,
        method: object = None,
        *,
        short_empty_elements: Flag = None,
    ) -> NoneClass:
        _answer(
            past(self._native).write,
            _target(file_or_filename, "write"),
            _optional_str(encoding, "write", "encoding"),
            None
            if _is_absent(xml_declaration)
            else _unwrap_bool(xml_declaration, False),
            _optional_str(default_namespace, "write", "default_namespace"),
            _optional_str(method, "write", "method"),
            short_empty_elements=_unwrap_bool(short_empty_elements, True),
        )
        return none

    def __str__(self) -> str:
        return repr(self._native)


@final
class IterParseIterator(_IteratorBase[Any], name="IterParseIterator"):
    """What `iterparse` answers: `(event, element)` pairs as the parser meets them.

    `root` is the document's root once every pair has been read, as in Python.
    """

    __slots__ = ("_iterparse",)

    _iterparse: Any

    @classmethod
    def _over(cls, native: Any) -> IterParseIterator:  # noqa: ANN401 — CPython's private iterator
        def pairs() -> Iterator[Tuple]:
            for event, value in _answer(lambda: iter(native)):
                yield Tuple(Str(event), _poop(value))

        def guarded() -> Iterator[Tuple]:
            # A malformed document fails on the pair that meets it, not when
            # `iterparse` is sent: reword that failure as `parse`'s is.
            iterator = pairs()
            while (pair := _answer(next, iterator, None)) is not None:
                yield pair

        it = cls(guarded())
        it._iterparse = native
        return it

    @property
    def root(self) -> Element | NoneClass:
        root = getattr(self._iterparse, "root", None)
        return none if root is None else Element._of(root)

    def close(self) -> NoneClass:
        self._iterparse.close()
        return none


def _wanted(events: object, selector: str) -> list[str] | None:
    """The names of the events to report, `None` for the parser's own choice."""
    if _is_absent(events):
        return None
    if not isinstance(events, Iterable):
        raise mirrors.TypeError(
            f"#{selector}'s events must be a collection, got {_kind(events)}"
        )
    return [_a_str(event, selector, "event") for event in events]


class XMLPullParser(Object, name="XMLPullParser"):
    """Python's `XMLPullParser`: a document fed in parts, its events read between them.

    `iterparse` reads a file to its end; this one never waits for more, so a
    program feeds it what a socket has sent so far.
    """

    __slots__ = ("__weakref__", "_native")

    _native: Any

    def __init__(self, events: object = None) -> None:
        self._native = _answer(_ET.XMLPullParser, _wanted(events, "XMLPullParser"))

    def feed(self, data: object) -> NoneClass:
        raw = _faithful(data)
        if not isinstance(raw, (str, *BUFFERS)):
            raise mirrors.TypeError(
                f"#feed's data must be a str or a bytes, got {_kind(data)}"
            )
        _answer(self._native.feed, raw)
        return none

    def read_events(self) -> Generator:
        """The `(event, element)` pairs met since the last were read.

        A malformed document fails here, on the pair that meets it, as in Python.
        """

        def pairs() -> NativeGenerator[Tuple]:
            native = self._native.read_events()
            while (pair := _answer(next, native, None)) is not None:
                yield Tuple(Str(pair[0]), _poop(pair[1]))

        return Generator._of(pairs())

    def flush(self) -> NoneClass:
        _answer(self._native.flush)
        return none

    def close(self) -> NoneClass:
        try:
            _answer(self._native.close)
        except AttributeError as exc:
            # Python's is left with no parser to close.
            reraise_programs_own(exc)
            raise mirrors.AttributeError(
                "#close was already sent to this XMLPullParser"
            ) from None
        return none


# --- the module ---------------------------------------------------------------


def _option(value: object) -> object:
    """An option of `canonicalize`: a flag, or the names it is about."""
    names = walked(value)
    return to_python(value) if names is None else [to_python(name) for name in names]


def _serialize(  # noqa: PLR0913 — Python's signature
    fn: Callable[..., Any],
    selector: str,
    element: object,
    encoding: object,
    method: object,
    *,
    xml_declaration: object,
    default_namespace: object,
    short_empty_elements: object,
) -> Any:  # noqa: ANN401 — the native's
    return _answer(
        fn,
        _an_element(element, selector),
        _optional_str(encoding, selector, "encoding"),
        _optional_str(method, selector, "method"),
        xml_declaration=None
        if _is_absent(xml_declaration)
        else _unwrap_bool(xml_declaration, False),
        default_namespace=_optional_str(
            default_namespace, selector, "default_namespace"
        ),
        short_empty_elements=_unwrap_bool(short_empty_elements, True),
    )


_C14N_OPTIONS = frozenset(
    {
        "with_comments",
        "strip_text",
        "rewrite_prefixes",
        "qname_aware_tags",
        "qname_aware_attrs",
        "exclude_attrs",
        "exclude_tags",
    }
)


@final
class ElementTree(Object, name="ElementTree"):
    """Python's `xml.etree.ElementTree`, as a class: `ElementTree.fromstring("<a/>")`.

    Every name in Python 3.15's `ElementTree.__all__` but `QName` and the
    parser and builder classes (`XMLParser`, `TreeBuilder`, `C14NWriterTarget`).
    `tests/test_types/test_elementtree.py` holds the class to the rest, so a
    function a later Python adds fails the suite.
    """

    __slots__ = ()

    Element = Element
    ElementTree = Tree
    ParseError = ParseError
    XMLPullParser = XMLPullParser

    def __new__(cls, *_args: object, **_kwargs: object) -> Never:
        raise mirrors.TypeError(
            "ElementTree has no instances — send its functions to the class, "
            'as in ElementTree.fromstring("<a/>")'
        )

    @staticmethod
    def Comment(text: object = None) -> Element:
        return Element._of(ET.Comment(_optional_str(text, "Comment", "text")))

    @staticmethod
    def ProcessingInstruction(target: Str, text: object = None) -> Element:
        return Element._of(
            ET.ProcessingInstruction(
                _a_str(target, "ProcessingInstruction", "target"),
                _optional_str(text, "ProcessingInstruction", "text"),
            )
        )

    PI = ProcessingInstruction

    @staticmethod
    def SubElement(
        parent: Element, tag: Str, /, attrib: object = None, **extra: object
    ) -> Element:
        return Element._of(
            _answer(
                ET.SubElement,
                _an_element(parent, "SubElement", "parent"),
                _native(tag),
                _attributes(attrib, extra, "SubElement"),
            )
        )

    @staticmethod
    def dump(elem: object) -> NoneClass:
        _answer(ET.dump, _tree_root(elem, "dump"))
        return none

    @staticmethod
    def fromstring(text: Str) -> Element:
        return Element._of(_answer(ET.fromstring, _document(text, "fromstring")))

    @staticmethod
    def XML(text: Str) -> Element:
        return Element._of(_answer(ET.XML, _document(text, "XML")))

    @staticmethod
    def fromstringlist(sequence: object) -> Element:
        if not isinstance(sequence, Iterable):
            raise mirrors.TypeError(
                f"#fromstringlist's sequence must be a collection, got {_kind(sequence)}"
            )
        parts = [_document(part, "fromstringlist") for part in sequence]
        return Element._of(_answer(ET.fromstringlist, parts))

    @staticmethod
    def tostring(  # noqa: PLR0913 — Python's signature
        element: Element,
        encoding: object = None,
        method: object = None,
        *,
        xml_declaration: Flag = None,
        default_namespace: object = None,
        short_empty_elements: Flag = None,
    ) -> Str | Bytes:
        return _poop(
            _serialize(
                ET.tostring,
                "tostring",
                element,
                encoding,
                method,
                xml_declaration=xml_declaration,
                default_namespace=default_namespace,
                short_empty_elements=short_empty_elements,
            )
        )

    @staticmethod
    def tostringlist(  # noqa: PLR0913 — Python's signature
        element: Element,
        encoding: object = None,
        method: object = None,
        *,
        xml_declaration: Flag = None,
        default_namespace: object = None,
        short_empty_elements: Flag = None,
    ) -> List:
        return _texts(
            _serialize(
                ET.tostringlist,
                "tostringlist",
                element,
                encoding,
                method,
                xml_declaration=xml_declaration,
                default_namespace=default_namespace,
                short_empty_elements=short_empty_elements,
            )
        )

    @staticmethod
    def indent(tree: object, space: object = None, level: object = None) -> NoneClass:
        root = _tree_root(tree, "indent")
        _answer(
            ET.indent,
            root,
            "  " if _is_absent(space) else _a_str(space, "indent", "space"),
            an_int(level, "indent", "level", 0),
        )
        return none

    @staticmethod
    def iselement(element: object) -> Boolean:
        return to_boolean(isinstance(element, Element))

    @staticmethod
    def iterparse(source: object, events: object = None) -> IterParseIterator:
        wanted = _wanted(events, "iterparse")
        native = _answer(ET.iterparse, _source(source, "iterparse"), wanted)
        return IterParseIterator._over(native)

    @staticmethod
    def parse(source: object) -> Tree:
        return Tree._of(_answer(ET.parse, _source(source, "parse")))

    @staticmethod
    def register_namespace(prefix: Str, uri: Str) -> NoneClass:
        _answer(
            ET.register_namespace,
            _a_str(prefix, "register_namespace", "prefix"),
            _a_str(uri, "register_namespace", "uri"),
        )
        return none

    @staticmethod
    def canonicalize(
        xml_data: object = None,
        *,
        out: object = None,
        from_file: object = None,
        **options: object,
    ) -> Str | NoneClass:
        for name in options:
            if name not in _C14N_OPTIONS:
                raise mirrors.TypeError(f"#canonicalize has no option named {name}")
        data = None if _is_absent(xml_data) else _document(xml_data, "canonicalize")
        sink = None
        if not _is_absent(out):
            sink = out._file if isinstance(out, File) else filelike(out, "write")
            if sink is None:
                raise mirrors.TypeError(
                    f"#canonicalize's out must be a file, got {_kind(out)}"
                )
        source = (
            None
            if _is_absent(from_file)
            else _source(from_file, "canonicalize", "from_file")
        )
        natives = {k: _option(v) for k, v in options.items()}
        answer = _answer(ET.canonicalize, data, out=sink, from_file=source, **natives)
        return none if answer is None else Str(answer)

    @staticmethod
    def XMLID(text: Str) -> Tuple:
        root, ids = _answer(ET.XMLID, _document(text, "XMLID"))
        return Tuple(
            Element._of(root),
            Dict._wrapping({Str(k): Element._of(v) for k, v in ids.items()}),
        )
