# 144. ElementTree is an injected class mirroring xml.etree.ElementTree

Date: 2026-12-08

## Status

Accepted

Amended by [341. What Python walks is walked in POOP too](0341-what-python-walks-is-walked-in-poop-too.md)

Amended by [370. ElementTree holds XMLPullParser](0370-elementtree-holds-xmlpullparser.md)

## Context

A POOP program cannot read or write XML. `import xml` is refused (ADR 9), and no POOP type answers a document. ADR 94 made `Math` an injected class mirroring Python's `math` module, and later ADRs did the same for other modules; every other module is its own decision. ADR 111 gave POOP the disk through `Path`, with no sandbox, as Python has it, and ADR 114 made what is an attribute in Python an attribute in POOP.

The project owner asked for `xml`. Unlike the modules mirrored so far, `xml` is a package: `xml` and `xml.etree` hold nothing a program calls, and the work is in `xml.etree.ElementTree`, which Python programs import as `ET`. Beside it the package carries `xml.dom.minidom`, a DOM with a long API, and `xml.sax`, which calls back into handler classes a program subclasses. The rules set for `Math` hold: a module's constants are attributes, and a message lives on a POOP type only when Python has a builtin or a method of that type behind it. Python's `str` has no XML method.

XML parsers are a known attack surface: an entity that expands to itself many times over (the "billion laughs"), quadratic blowup, and an external entity that makes the parser read a file or a URL. CPython's `xml.etree.ElementTree` parses through `expat`, and Python's documentation lists it as safe against each of these with `expat` 2.6 or later: `expat` refuses an entity that amplifies its input past a limit, and `ElementTree` never resolves an external entity. POOP runs on CPython 3.15, whose `expat` is 2.8.

CPython's `Element` keeps its attributes in a plain `dict` and refuses a subclass of `dict`, so it cannot hold a POOP `dict` as `attrib`.

## Decision

`ElementTree` is injected into every program beside the other injected classes, under the name of the module, as `ET` is in Python. It has no instances. `xml.dom.minidom` and `xml.sax` are not mirrored.

Every name in Python 3.15's `xml.etree.ElementTree.__all__` is reachable from `ElementTree`, under its name and with its parameters, except `QName` and the parser and builder classes (`XMLParser`, `XMLPullParser`, `TreeBuilder`, `C14NWriterTarget`), and except the `parser` parameter, which takes one of them:

- `ElementTree.Element` is a POOP type that answers the methods of Python's `Element`. Its `tag`, `text`, `tail` and `attrib` are attributes, assigned as in Python (ADR 114). `attrib` answers a `dict` that reads and writes the element's attributes, live, as Python's does.
- An `Element` is a collection of its children: `e.len()`, `e.at(0)`, `e.at_put(0, child)` and every collection message walk them, as `len(e)`, `e[0]` and `for child in e` do in Python. `find` is Python's, which takes a path; the collection message `find`, which takes a block, is not an element's. Two elements are equal when they are the same element, as in Python.
- `ElementTree.ElementTree` is the document type Python spells the same way, with `getroot`, `find`, `findall`, `findtext`, `iter`, `iterfind`, `parse` and `write`.
- `Comment`, `PI`, `ProcessingInstruction`, `SubElement`, `fromstring`, `XML`, `fromstringlist`, `tostring`, `tostringlist`, `indent`, `dump`, `iselement`, `iterparse`, `parse`, `register_namespace`, `canonicalize` and `XMLID` are messages of the class. A comment's or a processing instruction's `tag` is `ElementTree.Comment` or `ElementTree.PI`, as in Python.
- `ElementTree.ParseError` is the mirror of `ParseError`, reached only through `ElementTree`. It derives from `Exception`, where Python's derives from `SyntaxError`, which POOP does not mirror.

A document is read from a file name, a `Path` or a `File` from `Path.open`, and `write` and `canonicalize`'s `out` write to the same, reading and writing the disk as `Path` does, with no sandbox (ADR 111).

Parsing is CPython's, through `expat`, with no extra guard: the billion laughs is refused with `ParseError: limit on input amplification factor (from DTD and entities) breached`, and an external entity is left undefined, never fetched. `tests/test_types/test_elementtree.py` pins both, so a CPython built against an older `expat` fails the suite instead of parsing a hostile document.

Refusals follow ADR 38: a wrong kind in POOP's words (`#fromstring's text must be a str or a bytes, got an int`, `#append's subelement must be an Element, got an int`), and a wrong value in `ElementTree`'s own sentence (`no element found: line 1, column 3`, `cannot serialize 1 (type int)`).

## Consequences

- `import xml.etree.ElementTree as ET`, and every import from `xml`, is answered with `import is forbidden — xml.etree.ElementTree is already in scope as ElementTree, as in ElementTree.fromstring("<a/>")`. The general sentence lists `ElementTree`.
- A program's own class named `ElementTree` is refused as a shadow of an injected name.
- A program that ported `ET.` reads `ElementTree.`; the rest of Python's documentation of the module applies, with `e[0]` written `e.at(0)`.
- A program that wants a streaming parser with a target, a `QName`, a DOM or SAX has none. Each is its own decision.
- Each read of a child answers a new POOP `Element` around the same CPython element; equality and hashing follow the element, not the wrapper.
- `tests/test_types/test_elementtree.py` holds `ElementTree` to `__all__` less the five names left out: a name a later Python adds fails it until `ElementTree` answers it.
